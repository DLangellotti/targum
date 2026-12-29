# targum — design

**This file governs every visible surface.** It is not advisory and it is not a starting
point to riff on. Read it before changing anything visual.

It replaced `Design updated.pdf` on 2026-08-29 as the authority. The PDF is where all of
this came from and is still worth looking at for the drawings — the mark at four sizes, the
lockups, the type specimens — but where the two disagree, **this file wins**, and a change
made here is the change. The PDF cannot be edited by the people and processes that edit the
code, which is how it came to be out of date in three places while still being called
binding.

Section numbers are the PDF's, kept because the stylesheets cite them: `tokens.css` says
"Functional colour (§4)" and "Gloss (§9) is light on glass" and those references should keep
resolving. §12 is new and records where the code knowingly departs.

`tests/test_brand.py` enforces the half a machine can check — palette, radii, type scale,
focus colour, no emoji, lowercase name, no exclamation marks, no gamification, motion always
optional. **When a brand test fails, the code is wrong, not the test.** Change the test only
when this file changes first.

---

## 1 · The idea

targum is a reading app for language learners: a text and its translation held in parallel,
sentence by sentence. The identity extends the reading surface rather than sitting on top of
it — **the brand is the page**.

The identity is matte; the UI may shine, measured. **The mark, lockup and wordmark are flat
forever** — no gradients, bevels or metallic ramps on them, ever. Interactive and celebratory
UI elements may carry the gloss recipe and hover lift in §9. Metallic gold ramps stay banned
everywhere.

**A text that carries media opens as its media.** The bar says it can be heard — ▶, play,
first among its tools (a drawing since 2026-10-08, §12) — and the strip comes up when it is pressed (§12, 2026-10-05); a
picture is on. Nothing plays until pressed — inside a playlist a swipe is a press, see
§12 (2026-09-23) — and the text is still the page. This replaced
"the reader is a reader, not a player" on 2026-09-03 — see §12. What that sentence also
meant still holds: engagement is welcome, arcade is not. Streaks,
goals and milestones are a ledger: real counts in serif tabular numbers, leaf for
achievement, iris for novelty, celebration in type rather than motion. No mascots, no flags
(one exception, the language menu — §12, 2026-09-14), no emoji.

Positions deliberately avoided: heritage gold (the Orthodox-publisher shelf), Koren's
burgundy `#800020`, the language-app orange, and everyone's blue.

## 2 · The mark

Two staggered columns: the source begins, the translation follows one line later. **The ink
column is always the source; the accent column is always the translation.** Script-neutral by
construction — it carries Hebrew, Arabic, Cyrillic and Latin equally.

- Clear space: half the mark's height on all sides.
- Minimum size: 16 px on screen, 4 mm in print.
- Single-colour versions — all-ink on paper, all-paper on ink, all-accent — are all legal.
  The accent is optional in the mark; it is never the mark.
- Two-colour on brand surfaces; single-colour everywhere small or third-party.

## 3 · The lockup

- The wordmark is the reading face at weight 600, **always lowercase** — even at sentence
  start — with −0.01em tracking.
- Lockup minimum width 72 px / 18 mm; below 24 px the wordmark drops and the monogram
  stands alone.
- RTL: the mark mirrors legitimately. The stagger flips with the page — that is the mark
  reading right-to-left, not a mistake — and leads from the right. The Hebrew wordmark is
  תרגום, same face and weight.
- **The mark always leads the reading direction.**

## 4 · Colour

Warm paper, warm ink, one accent hue. There is one look, and it is light (§12, 2026-09-19).
The second column below is the **ink surface** — §9's inverted block, a film's letterbox, the
public pages' band: a dark surface *on* a light page, never a dark page. The accent
**splits** across the two: a deep cut works on paper, a pale cut works on ink. The pale cut appears on light
surfaces only as a 12–22% wash (kept words, highlights, row tints). What keeps this off the
ArtScroll shelf is not the hue but the finish: **always flat, never a ramp, never a large
field, never text below the ratios shown.**

| role | on paper | on ink | use |
|---|---|---|---|
| page | `#fbf9f5` | `#171614` | surface |
| page · raised | `#f3efe7` | `#201e1b` | cards, hovers |
| rule | `#e2dcd1` | `#322e29` | hairlines only |
| ink | `#1c1a17` · 15.7:1 | `#e6e1d8` · 13.9:1 | reading text — AAA |
| muted | `#6b645c` · 5.5:1 | `#9a9288` · 5.9:1 | translation, chrome — AA |
| accent · working | `#7a5c38` · 5.8:1 | `#c8a778` · 8.0:1 | links, buttons, interactive |
| accent · wash | `#c8a778` at 12–22% | `#c8a778` at 12–22% | kept words, highlights; never text |

**One accent hue, and it is rationed.** Reserved for the single primary action in a view and
for what the reader has kept. Selection is quiet ink (`#6b645c` with paper text), never
accent. *(On the desk a chosen tab or filter is a pill filled in the primary since
2026-10-09 — §12, "The boards are the desk", 2026-10-09. On the reader's page, selection is still quiet ink; its bar's live view and marks switch are the teal wash since 2026-10-09 — §12, "The reader's chrome is the desk's".)* The accent is never body text and never a large field.

### Functional colour

The page stays calm; the moments get colour. Three brighter hues are allowed in UI features
— feedback, progress, badges, charts — **never in the identity**. One functional hue per
moment; flat always; text only at these working cuts; washes at 12–22%.

- **leaf** `#5a7340` (5.0:1) · on ink `#a8c37e` (9.3:1) — progress, success, "known"
- **clay** `#b4553f` (4.6:1) · on ink `#e0937d` (7.4:1) — cost, errors, destructive
- **iris** `#6b5a8e` (5.7:1) · on ink `#b3a3d6` (7.9:1) — phrases, discovery, "new"

Green and purple are the two positions nobody in the category owns; blue and orange stay
out. The mark, lockup and wordmark remain ink + gold only.

Worth knowing while reading the code: clay sits close to the accent under protanopia, so an
error must never rest on colour alone — the wording carries it too, which §6 already
requires.

### Bright set — peak moments

Four vivid colours for highs and rare circumstances. They live on ink panels as fills, chips
and glyphs; on paper only as ≥3:1 graphics; text at these colours only on ink. Still one hue
per moment.

- **sun** `#e2a33c` (8.2:1 on ink) — streak milestones, the daily spark
- **leaf-bright** `#7ba646` — goal smashed, personal best
- **iris-bright** `#8e74c9` (4.7:1) — rare finds, a perfect week
- **rose** `#c2517a` (4.1:1, large glyphs only) — records, special events

Measured, `--sun` (2.09:1) and `--leaf-bright` (2.70:1) do not reach 3:1 on paper, so those
two are **ink-panel only**.

### Supporting

Focus ring `#1f6f6b`, teal, everywhere: the desk, the reader and the public pages alike.
It is 4.81:1 on the ground `#ece7de`, 5.83:1 on a card `#fffdf9` and 5.63:1 on the
reader's paper `#fbf9f5`, where the gold it replaced measured 2.31, 2.80 and 2.71, under
WCAG 1.4.11's 3:1. On an ink surface — a film's frame — the ring is teal on ink,
`#6fb8b3` (7.91:1 on `#171614`), since teal itself is only 3.05:1 there. See §12,
2026-10-11. The gold `#b8935e` stays the mark's and the mail's, and is never a ring. The mark's translation column on paper is its own value, `#a5824f` —
the working accent goes muddy at 22 px wide. Deep paper is structural: desk `#ece7de`, rail
`#e7e1d6`, divider `#e6e1d8` — never a text background.

**The knowledge ramp climbs to leaf, not gold** — see §12.

## 5 · Type

Type is where targum's presence comes from. The wordmark face is the reading face — the brand
is the page.

- **Reading (Latin):** Iowan Old Style → Palatino Linotype → Palatino → Georgia → Times New
  Roman → serif.
- **Reading (Hebrew):** its own stack, not appended to the Latin one, and **carried in the
  page rather than named** — see §12.
- **UI:** `system-ui` *(the chrome's face, Source Sans 3, carried in the page, on the reader as on the desk since
  2026-10-09 — §12, "The reader's chrome is the desk's")*. **Details:** `ui-monospace` for keys, hexes and counts (tabular
  numerals) *(not a quote card's facts, which are the desk's face since 2026-10-10 — §12, "A
  pressed card follows its build")*.
- **Scale:** display 1.75rem/600 · headings 1.5em/600 · reading 1.0625rem (17px) · gloss
  0.9375rem · UI 0.8125rem · labels 0.6875rem uppercase at 0.06em.
- **Landing display:** 2.75rem/600, 2.25rem under 40rem — the one headline of a public
  landing page, and nowhere inside the product. Line-height 1.1, `text-wrap: balance`.
  Added 2026-08-31; see §12.
- **Measure:** one reading column is 34rem; the source–translation gutter is 2.5rem.

**Bilingual parity:** Hebrew and Latin share every screen at the same font-size — **never
scale Hebrew down**. Parity comes from leading: **1.75 Latin, 1.95 Hebrew**. *(On the reader
the line read stands a size above its translation since 2026-10-09, in every language —
§12, "The reader's chrome is the desk's"; Hebrew is still never scaled down.)*

## 6 · Voice

Two registers, and which one applies depends on who is reading.

- **Inside the product, targum talks to the reader, warmly and directly.** It speaks as
  "we" and to "you", the way a person behind a counter would: "Thanks for the link. We're
  working out how long it'll take." Thank the reader when they hand us something — a link,
  a file, a correction. Say what we are doing while we do it ("We're reading the page"),
  and what happens next in the reader's own time ("Your first chapter will be ready in
  about 4 minutes"). Contractions are welcome. Somebody who has already chosen targum is
  not sold to again, and is never talked down to. See §12, 2026-09-13.
- **Inside the product there is no price.** The reader pays by the month; what a thing
  takes is said in minutes and in their hours, never as a price, a quote or a sale.
- **On public pages — landing, pricing — the copy sells.** *(The weekly's front left this
  list on 2026-10-09: a series is a page of the desk now — §12, "A series is one page of
  the desk, for everyone".)* A stranger
  owes targum nothing and will leave in seconds, so lead with what they get, name it in
  their words rather than ours, and ask for the sign-up plainly. Feature names that only
  make sense inside the team ("the shelf", "scenes", "the weekly") are the failure mode
  here, not enthusiasm.
- **Persuasion yes, inflation no.** No superlatives, no manufactured urgency, no claim the
  product cannot keep. The strongest line is usually the specific one: "an English
  translation beside every line" beats "the best way to read Hebrew."
- Second person for the reader's actions ("Tap a word…").
- **A control names what the person will do with this thing: read, listen or watch.**
  "The reader" is the product's word for the page and for whoever is at it, and it stays
  (§1, §13). But many come to listen and to watch (David, 2026-09-19), and a button that
  says "Start reading" over a video is talking to somebody else. A row knows what it
  carries, so its verb follows it — Continue watching, Start listening — and where no
  row is known yet the word is the neutral one: Open. The ledger counts "days on targum"
  and "words learned on targum", not days reading. targum-internal#337.
- An error says in words what went wrong; colour alone never carries it — see §4.
- **The name is always lowercase: targum**, even at sentence start.
- No emoji, no exclamation marks, **no invented currency** — engagement counts real things
  ("12 days reading", "500 words known"), never XP, points or levels. Milestones brag the
  brand's way: "the page is 31% quieter than when you began." Missed streak days are quiet,
  never red.
- **And short.** Warm is not long. A line is one or two sentences, and a button or a link
  is one or two words: "Send a link", not "Email me a link"; "Delete", not "Move to the
  trash". No filler that says nothing — no "Oops", no "Awesome", no "Just a moment
  please" — and no answering the question nobody asked.
- **When something goes wrong, we own it** and say what the reader can do: "We couldn't
  open that page. Try pasting the text itself." Never blame the reader, never go vague.
- **What the chat writes is chrome when it is English and content when it is Hebrew.**
  Every English sentence the assistant produces obeys this section in full; the Hebrew
  it writes for a learner is a text, and the English rules do not reach it. A model's
  output is in no stylesheet or template, so `test_brand.py` cannot see it: the rules
  live in `chat/prompts.py`, and `test_chat_prompts.py` asserts over that file that each
  is still said. Added 2026-09-05; see §12.

## 7 · Iconography

No icon font, no emoji, no icon library. Icons are tiny inline SVG strokes at text weight:
**16px viewBox, no fill, stroke `currentColor` at 1.4, round caps** — line diagrams of what
they do (the three reading-mode glyphs are literally the three layouts). Typed characters
elsewhere: ← → per reading direction, × to close and after a number as a multiplier
(1.25×), A− A+ as themselves. (`?` was one of them until 2026-09-19: the reader's
keys say "Keys" now — §12, "The picture's keys say what they do".) The box's three actions are glyphs — a microphone, an
arrow, a loudspeaker, from `_glyphs.html.j2` — with the word kept as the control's label
(2026-09-10); the `+` beside them stays typed.

## 8 · Surfaces, states, motion

- In the reader, resting surfaces are flat: raised paper, 1px rule border, radii 4–8px —
  exactly 4 controls, 5 rows, 6 cards, 8 panels, 999 pills, never snapped. Shadows exist
  only on floating overlays (gloss card, menus, tips). **On the desk (§13, since
  2026-09-11) the scale is its own** — 8 controls, 12 rows and fields, 16 cards, 24
  sheets and floating panels, 999 pills — and depth is three tiers rather than a line:
  rest, raised, floating. A hairline (ink at 8%) stands only where two same-tone
  surfaces meet.
- Hover lifts muted to ink; row hovers are 7–10% accent washes. Selection is ink-soft with
  paper text. Focus is a 2px `#1f6f6b` ring (`#6fb8b3` on ink). In the reader a hovered line wears the same
  raised band as the line being said — except while a voice is going, when the band is
  the voice's alone and a hovered line takes a 1px rule outline instead, so the pointer
  never reads as the voice having jumped (targum-internal#420).
- **Motion is rare and purposeful:** the mode pill slides 240ms on
  `cubic-bezier(0.32, 0.72, 0, 1)`; mode switches settle with a 200ms fade. On the desk
  one curve moves everything, `cubic-bezier(0.2, 0.8, 0.2, 1)`, 240ms in and 160ms out,
  and a press gives to 0.98. Everything honours `prefers-reduced-motion`.
- **RTL is structural, not cosmetic:** logical CSS properties throughout, so every layout
  mirrors itself. Never `left`/`right`.
- **A control a thumb presses answers a tap over 44px.** Where a coarse pointer is the
  input — `(hover: none) and (pointer: coarse)` — every control in the chrome reaches at
  least 44px, drawn at that size or given the reach with a centred `::after`. The icon
  itself may stay small; what must be 44px is what answers the tap.

  **The reach may cross a margin; it may not cross the text.** The per-line play button
  takes its 44px and is safe doing so because it stands in the gutter, outside the pair —
  a reach that grew over the words instead would take taps meant for them, and tapping a
  word is what the reader came to do.

  The rule lived in `reader.css` as two selector lists nobody had written down, and it
  drifted: the picture's × had its 44px while the mode and corner keys beside it did not,
  and neither did the speed or the picture toggle in the strip. `test_brand.py` pins it
  now, and the list in that test is the registry — a new control belongs in it the day it
  is drawn.

  **A line of text that answers a tap is not a control — 2026-09-22.** The rule is about
  the chrome: keys, toggles, handles, the things drawn to be pressed. A passage that
  reveals its translation when you tap it is text with a gesture on it, and the thing
  being tapped is the sentence itself, at whatever height the sentence is. Giving it the
  44px reach would put a floor under every line of a conversation and space out the
  reading to satisfy a rule written for buttons.

  So `.chat-pair` stays out of the registry, deliberately (targum-internal#241, David's
  call). What it must keep instead is the *keyboard* path, because that is the access the
  44px was standing in for: the pair is focusable and Enter toggles it, and the toggle at
  the head of the thread reveals every pair at once for anyone who would rather not aim
  at a line at all.

  The test for whether something is a control: **would it still be there with nothing to
  read?** A play key would. A line of Hebrew would not.

## 9 · Building screens

The palette is warm, but screens must not be a wash of brown on beige. **Contrast is the
engagement mechanism:** near-white pages, full-ink text, hue concentrated where the reader
acts.

- **Text is ink.** Anything the reader came for — body text, headings, numbers they earned —
  is full ink (15.7:1 on paper, 13.9:1 on an ink block). Muted `#6b645c` is for genuinely secondary lines
  only (translations at rest, captions, metadata), never for primary content, and never
  below 13px on raised paper. Brown `#7a5c38` is a link-and-button colour, never a text
  colour for paragraphs.
- **The page is near-white, not beige.** Text sits on `#fbf9f5` / `#faf8f4` only. The deep
  paper tones are structural — desks, rails, dividers — never a text background.
- **One raised layer per view.** Raised paper `#f3efe7` marks one level of grouping; stacking
  beige on beige is exactly what makes a screen sleepy. If a card needs a card, use a
  hairline.
- **Ink inversion is the wake-up move.** One block per screen may invert to the dark surface
  (`#171614` with `#e6e1d8` text and pale-cut hues) — stats, a milestone, a hero moment. It
  is the highest contrast available; spent on one block it is striking, spent on three it is
  a dark theme — and there is no dark theme (§12, 2026-09-19).
- **Hue budget:** roughly 80% paper + ink, 15% structural neutrals, 5% hue — and the 5% goes
  where the reader acts or achieved something, never into decoration.
- **Interactive means visibly different.** Every tappable element carries ink or a hue:
  ink-filled calls to action, accent links and working buttons, ink-bordered secondary
  buttons, leaf progress, iris novelty. **A beige button on a beige card is forbidden.**
- **Calls to action are ink.** The button that asks somebody to act — sign in, start
  reading, the door on a public page — is the max-contrast pair: ink-filled, paper text,
  weight 600; on an inverted block it flips to paper with ink text. The accent keeps the
  product's working actions (play, Save, Send it) and links, where its calm is the
  point — as a call to action on warm paper it whispered. Added 2026-08-31; see §12.
  *(Inside the product since 2026-10-09 the doors' one press — sign in, Connect, Open it,
  Subscribe — is filled in the primary, as the boards draw it; ink stays the public
  pages' call to action and the Talk pill's — §12, "The desk's controls are one layer".)*
- **The chat page is one more surface, not a widget.** `/chat` takes the rules of any
  page inside the product: the thread is its one raised layer; the reader's lines and
  targum's are the same ink under a quiet label, never two colours of bubble; sending is
  a working action and takes the accent; the send button, the new-conversation door and
  the rows of the list are in `test_brand.py`'s thumb registry. Added 2026-09-05.
  *(Amended 2026-11-15, David: for the reader's lines, superseded by "Talk is a sheet
  over a dimmed page", 2026-10-09 — the reader's lines are in the teal wash at the end
  edge, targum's on the card.)*
- **The box is the front door, and it is not a raised layer.** The same field stands
  on Learn, under the ledger's own sentence, and on the conversation page, from one file
  (`_composer.html.j2`): a hairline field on paper, Send in the accent, Speak and the
  `+` for a file as ink-bordered working controls. On both pages something else has the
  view's one raised layer. Added 2026-09-06; see §12.
- **Numbers at display sizes are ink or leaf.** Gold is the record colour inside charts, not
  a headline colour; gold display type on cream is the sleepy publisher look this brand
  exists to avoid.
- **Max-contrast pair.** Feature and engagement screens may step up from paper/ink to
  `#fffdf9` on `#121110` (18.6:1 measured) when the moment should feel switched on.
- **Gloss recipe.** Interactive and celebratory elements may carry a top-down white sheen:
  ≤14% (`--gloss`) on primary buttons and progress fills, ≤22% (`--gloss-strong`) on
  celebration chips, plus a soft hover lift (`--lift`: 0 2px 10px at 10%). Gloss is **light
  on glass, never metal**: one sheen per element, never on the mark or lockup, never a
  gold-to-gold ramp, never on a resting text surface.

## 10 · Never

- Metallic golds, bevels, emblems, or any gradient on the mark, lockup or wordmark —
  "printed sefer" is the wrong century and the wrong product. (UI gloss per §9 is the only
  permitted sheen.)
- Mascots, squircle app-mark clichés, flag imagery — texts, not countries. (The language
  menu's small flags are the one exception: §12, 2026-09-14.)
- Burgundy `#800020` (Koren's), orange (the language-app default), blue (everyone's).
- Ritual objects **in the identity** — the mark, the lockup, the wordmark, the app icon,
  anything that stands for targum itself. A Hebrew letterform may be used as pure form
  there, never as an identity signal. Content surfaces are a different question and the
  answer changed on 2026-09-01: see §12.
- Scaling Hebrew below Latin; mirroring a letterform; the accent as body text or a large
  field.

## 11 · Files

The mark, lockup, favicons and app icons live in the design-system project, not this
repository: `assets/` holds `mark.svg` / `mark-dark.svg` / `mark-mono.svg`, `favicon.svg`
(auto light–dark) plus `favicon-16/32.png`, app-icon SVGs and full-bleed PNGs
(1024/512/192, apple-touch-180), `lockup.svg` / `lockup-dark.svg` / `lockup-rtl.svg`, and
mark-512 PNGs.

Lockup SVGs carry live text in the reading-face stack — outline before print use on systems
without Iowan Old Style or Palatino.

In *this* repository: tokens are the `:root` block of
`src/targum/render/assets/tokens.css`, which every page carries (since 2026-10-09; it was
the head of `reader.css` while every page carried that). What only the reader draws is
`reader.css`, which a reader and the public pages carry and the desk never does, and what
the reader and the desk both draw — the word's card, the thumb's reach, a refusal — is
`shared.css`; the Hebrew reading faces are
`src/targum/render/assets/fonts/`; the enforced rules are `tests/test_brand.py`.

How a page carries them (2026-10-18, §12 "A desk page loads its files once and keeps
them"): a reader and every page that can be opened off a disk, framed by a host, printed
or kept for offline bakes each file into itself and fetches nothing. A reader opened on
the site is handed with its files named, and keeps them (2026-10-29, §12 "A served reader
loads its files once"); the copy on disk is still whole. The rule under both is §12's of
2026-10-30: a reader fetches nothing from any other site, and saved for offline or
opened off a disk it loads no files from anywhere. A desk page (the
pages in `DESK_PAGES`, `render/builder.py`) names them instead, by address under
`/assets/<name>.<hash>.<ext>`, and the browser keeps them. Templates say which files a
page wants with `styles(...)` and `script(...)`, and the page decides how they ride, so
a template never inlines a file by hand. A page's data that rides as a file, such as the
Library's shelf, is JSON files the page asks for, `data_file(...)` (2026-10-22, §12
"The Library asks for its shelf"). A browser that has not kept the files is sent
the desk page whole (2026-10-19, §12 "A first visit gets the page whole").

## 12 · Where the code departs, and why

Each entry below was a deliberate decision with a date, kept here so nobody "corrects"
the code back to a rule that was already retired. (The count this line used to give had
fallen behind the entries by half; the dates are the index.)

### The word's card is a glance and three faces — 2026-12-27

David, 2026-12-27: the card was designed wrong, because it scrolled inside itself. Measured
on the live site, a verb's card on a desk was a 515px box holding 853px, with the stage
and Ask below its fold; on a phone the sheet was 380px (45svh) holding 903px, with the
stage two scrolls down. A whole verb card is 891px and a phone's sheet at full height is
804px, so no single screen can hold it, and the answer was never a bigger box
(targum-internal#787). David chose this over a card that grows into two columns and over
a panel docked beside the text, after seeing all three on the live card.

- **The glance is what a tap is for:** the word, its meaning and anything said about the
  meaning, the line that says what the word is here, and the stage with the word said at
  its end. It is the same on every card.
- **The rest is three faces under the stage**, named on a hairline: **The word** (how it is
  said, its accent, its form, the list of facts, its conjugation), **Its family** (the
  words of its root, how many of them are known, where it was met) and **Yours** (known by
  ear, your own meaning, the fix and Ask). The open face is ink with the teal rule under
  it; the others are soft. A face with nothing in it has no name.
- **The tallest face holds the area open**, so switching faces never moves the card or
  the stage. Pressing the open face again folds the card to its glance.
- **On a desk the card opens on the face last chosen** where it fits beside the word, and
  on its glance where it does not. A face the reader opens is study rather than a look,
  so it may stand over the line, anywhere between the bar and the foot. This is the one
  place the card covers its word, and only after the reader asked for more.
- **On a phone the sheet opens on its glance**, about 360px, so the word tapped stays in
  sight. A face's name, or a pull up on the sheet, opens one; the sheet grows to the
  window rather than stopping at 45svh.

What it does not change: what the card knows and asks, the five stages, the walk's keys,
and Your Words' own card.

### Up next is three texts at the reader's own level — 2026-12-21

David, 2026-12-17. He finished an upload he knew 79% of and was offered "At the
playground · The easiest text in the library". He asked why he was always offered the
easiest text, and answered what he wanted instead. It amends "What to read next is chosen
on running words" (2026-10-31) for the end of a text only.

- **The reader's own, asked at the finish.** The end of a whole text used to carry an
  offer baked in when the page was built, the same for every reader. An upload had nothing
  to step up from, so it was offered the easiest text in the library. Now a signed-in
  reader's page asks `/up-next` once the text is finished. The server measures the
  catalogue against the reader's marks, including the words the finish just marked.
  Signed out, offline, or with nothing that fits, the built-in offer stays. An upload has
  no built-in offer any more, so its end shows nothing until the answer comes.
- **The figure the reader sees.** The range is 80–90% of a text's distinct words, the
  share the end card and a Library row show (`coverage.measure`), and nothing under 75% is
  offered. Home's chooser still counts running words. David was asked which figure he
  meant and chose the one he sees, and he finds 98% "way too easy". So a text over 90% is
  never offered here, even where nothing else fits.
- **Three slots, side by side.** *Like this one* is the text in range that shares the
  most of this one's rarer words: each word counts by how few texts in the library use
  it, because an upload records no kind and no subject. *At your level* is the text in
  range nearest 85%. *A stretch* is the best-known text between 75% and 80%. Each is a
  different text, and a slot with nothing in it is left out rather than filled. Each one
  gives its share and its length.
- **What it still leaves out.** A text the reader finished, or finished a chapter of, on
  any device. A scene (beginner supply, and too short to measure). An older Hebrew the
  reader hasn't opened ("An older Hebrew waits until it is asked for", 2026-11-03),
  unless the text just finished is in that register.

### How you got here has a Today, and the level card says how it counts — 2026-12-16

David asked for two things, both on Your progress.

**Today** comes before Week in the period's `.seg`: Today | Week | Month | All time, and
Month still opens. Today reads the same per-day rows the other periods read, so it adds
up across devices like they do. Its figures are set against yesterday ("12% vs.
yesterday", "Same as yesterday"), and the words panel is titled "Words today". Today draws
the same days active as Week, the last seven days with today as the last square, and the
daily goal under them reads the same seven (David, 2026-12-16). A single square would
say nothing the figures above it don't; the week around it does.

**How we count your words** is a link under the Reading level card's line about the
ulpan scale. It goes to a new section on /how, `#counting`. The link is on Hebrew's
ladder only, the one /how explains, and in the page's language through `?lang=`. The
section says that a word is a dictionary word, counted once whatever its prefixes and
endings. It says the level is the known words among the commonest 5,000, and that hey
and vav also want words from the next 5,000. It shows the ladder as a table, read off
`level.ULPAN_KNOWN`, so the page and the card can't disagree. It says why common words:
they are most of any page. Like the rest of /how it names no model, and it has the one
example a count can have, the ladder itself.

### Hearing a shared text voices the shelf's copy — 2026-12-15

A text off the shared shelf opens at the same address as a reader's own, and "Hear this
section" was offered on it, but the press looked for the text in the reader's own home
only. Every shared Hebrew text with no recording answered "not found", and that was most
of the Library. David chose this over copying the text into the reader's home first.

- **The press writes the audio beside the shelf's copy**, so every reader of that text
  hears it from then on. It is the one request that writes to the shared shelf, and it
  writes only the section's audio, its manifest and the page drawn again around them,
  never the text, its translations or its words.
- **The reader who presses pays**, at the same estimate and through the same claim as a
  press on their own text. Nobody else is charged for hearing it afterwards.
- **One press at a time per section.** A second reader who presses while the first is
  being made is told it is on its way and is not charged. Only the first reader's page
  follows the job, since a job is shown to its owner alone.
- **A reader's own copy still wins** where they have one, the same precedence the page
  is served by, and its audio stays theirs.
- **The shelf's page is drawn for everybody**, with no one reader's languages, as the
  rebuild draws the shared shelf.

### Hebrew's top rungs count deeper, and a word ticked off counts whole again — 2026-12-15

David, the day after the entry below: "so you can have 5000 words and be c2?", and then "I
don't like the 'count as half' thing". Both are right. A count of the commonest 5,000 runs
out where the top rungs begin, so knowing 3,300 of them was vav, about C2, and nothing past
them was asked. And halving what a reader says they know made the number hard to explain.

- **Hey and vav also want words past the commonest 5,000.** Hey wants 3,000 of the next
  5,000 (Hebrew's 5,001st to 10,000th commonest lemmas, 60%) as well as its 2,750 among
  the commonest; vav wants 4,250 of them (85%) as well as its 3,300. Aleph to dalet are
  unchanged. No study gives these figures for Hebrew: they are ours, chosen strict on
  purpose, so a reader at vav knows close to all of the 10,000 commonest words.
- **The next 5,000 come from the same count** as the commonest: wordfreq's 60,000
  commonest forms through the build's annotator, lemmas ranked by summed frequency. The
  10,000 together cover 99.6% of the lemmatized running words; past about 12,000 the list
  thins, which is why the second count stops at 10,000.
- **Words to go add the two gaps**, since the lists share no word: a reader with every
  common word and none past them is 3,000 words from hey. The card's bar counts both.
- **A word the reader marks known counts whole again**, as it did before 2026-12-14. The
  reader still records a say-so word met again in a later finished section (`confirmed`),
  and nothing counts it, so the evidence is there if it is ever wanted.

### Hebrew's level counts common words, and a word ticked off counts half until it is met again — 2026-12-14

David, 2026-12-14, on his own Your Progress: "Ulpan level ו׳ · About C2" beside "84%" of
everyday conversation understood. Of his 7,106 known words, 6,689 came from "Finish, and
mark N words known", and the ulpan's weights (a rare word counting up to 2.8) turned the
rarest of them, 1,541 "extremely hard" words ticked off at the foot of Tanakh and Talmud
pages, into a third of his total. This amends the reader's half of "Your level, v3"
(2026-10-29) for Hebrew and nothing else.

- **A Hebrew reader's rung is the count of their known words among Hebrew's 5,000
  commonest lemmas**, as French, Russian and Italian have counted since targum-internal#659,
  and on the same thresholds: aleph 250, aleph plus 800, bet 1,350, bet plus 1,675, gimel
  2,000, dalet 2,400, hey 2,750, vav 3,300. Each rung keeps its letter and its CEFR. The two
  plus rungs sit halfway between their neighbours. Rarity no longer weighs anything: a word
  outside the 5,000 is not on the measure at all.
- **The 5,000 are our own count**, built offline as the other three were: wordfreq's 60,000
  commonest Hebrew forms (93% of its running words), each put through the annotator a build
  runs, so a lemma in the table is spelt as a lemma in a reader's list, and each lemma
  ranked by the summed frequency of its forms. Names, numbers and forms that split into two
  words are left out. Free and local; `common_lemmas.json` holds four bytes of a hash a
  lemma, never a word.
- **(Retired 2026-12-15, see above.) A word marked straight to known counts half until it is met again.** Ticked off at the
  foot, or tapped once to known, is the reader's say-so; a word that went through the
  learning steps counts whole, and so does one met again in a later finished section and not
  looked up there. Words marked before today cannot be told apart by how they were marked,
  so every one of them starts at half and is confirmed the same way. "Words known" in the
  totals band is not changed: it counts what the reader marked, and the level is what we
  measure.
- **The text ruler does not move.** A Native text is still placed by frequency rank against
  dalet 6,500, hey 9,000 and vav 12,000 ("Your level, v3"); those are a text's thresholds,
  calibrated on texts, and are now named as such. Only the reader's rung changed scale.
- **No notice.** The card shows the measured rung, as it always has. A reader whose rung
  fell is not told that it fell, or why.

### The daf's Hebrew words take the meanings targum holds — 2026-12-03

David, 2026-12-03, on Berakhot 2a: tapping הָאַשְׁמוּרָה in the Mishnah said "we found
nothing — write your own". "We should be able to find these words." The corpus was cut
with the Gemara's edition glossary alone ("The daf is laid out as Vilna printed it",
2026-12-01), so about one Hebrew word in a hundred on the daf had a meaning. It amends
that entry's "nothing is taken from the cache" for the daf's Hebrew, and keeps it for
the Gemara (`talmud.meanings`):

- **A Hebrew word on the daf** (a segment the page reads as Hebrew, and every word of
  Rashi, Tosafot and Steinsaltz's Hebrew) takes the Talmud's hand tables first (the
  argument terms and the abbreviations), then the meaning already held for it in the
  shared cache, the one its card shows on any other Hebrew text, then the edition's own.
  The cache is read, never added to: nothing is bought. Where the Mishnah's pointing
  says a lemma kept its article (האשמורה), the word is looked up without it.
- **A word of the Gemara still never takes the cache.** It takes the hand tables, then
  Steinsaltz's bold span on its own amud, then the meaning Steinsaltz gives the same word
  on other amudim, where that is his habit: four amudim or more, and at least 35% of what
  he gives it. One span read out of step is how של came to say "ostracism is". A lemma
  the page also meets in the Gemara is the Gemara's, as its list is.
- **A word written short is never the word it spells.** מתני׳ is "our Mishnah" from the
  abbreviations table, never the cache's "my loins"; with no entry it has the edition's
  meaning or none.
- **Klein is not asked by spelling.** Without the tagging's numbers a DICTA lemma
  reaches Klein's roots, not his words (דבר "to speak", אדם "to be red"), and it would add
  under one word in a hundred. Klein stays the Tanakh's, by number.
- **Filled where the amudim stand.** `targum talmud build --meanings-only` fills every
  built reader from the word tables it carries and the amud's own glossary, with nothing
  read or fetched again, and a new cut fills itself the same way.

### A text with no picture is its title, set, and a shelf is books on the ground — 2026-12-02

David, 2026-12-02, on #1411: "I would like the library to be designed in a more modern
way." Three directions were built and photographed; David chose this one (Direction A)
the same day.

- **The title is the cover.** On the Library's shelves a text with no picture of its own
  is its title set as a title page: the name in its own reading face, where it is from
  under it ("עבודה זרה יז."), and its English under a short rule, on the card's paper. The
  colour of its kind is a spine at the edge it is bound on (the right for Hebrew, Aramaic
  and Yiddish). This amends "Every text has a picture" (2026-10-08), whose letter tile
  stood on a field of its kind's colour: on the Aramaic shelf nearly every card was a grey
  box with one letter. The spine keeps one hue a tile, flat, never on text. The cover is
  asked for with `/thumb/<id>?bare=1`, which answers no content where there is no picture,
  and nothing shows until it has answered, so a picture never flashes a title first.
  Elsewhere (home, Your targums, See all's rows) the letter tile stays until this is
  judged. "One tile path" holds: it is still `TargumCovers.picture()`.
- **A playlist of fewer than four is its own name, set**, on the colour of a set, where it
  was a quarter of a square on beige.
- **A shelf is books on the ground.** The cover at four by five, raised by its shadow,
  lifted under the pointer; the words under it with no card round them. The white card
  round every text (P5, 2026-10-09) goes. Under a desk's width a shelf is one row that
  scrolls sideways and shows the edge of the next, where it hid all but two or three.
- **What a card says once is said once.** The title under a set cover, and "Not measured
  yet" under every card, are a screen reader's alone; the line over the shelves already
  says the shares wait for marks.
- **The doors are one line high** at a desk, the name and count at the start and the
  Hebrew name at the end, five to a line.

### A portion's aliyot are ticked where they are read — 2026-12-02

David, 2026-12-02. Finishing an aliyah was recorded, against the portion's own text and
section, and shown nowhere: the Tanakh map checks a chapter only once every verse of it
is read, and one aliyah is seldom a whole chapter (Vayeshev's second is Genesis
37:12–22, eleven of thirty-six verses), while a portion's contents page is served as it
was built and never says what the reader has read. He chose all three of these.

- **A portion's contents checks the aliyot you finished.** Signed in, each finished row
  of a portion's or a day's contents says Read beside its check, in leaf, as a library
  text's contents page draws it (`.parts-state.read`). The server draws it on the copy it
  hands the reader (`serve.read_marks`), after the page everybody gets has been kept, so
  signed out the page is the same bytes as before, a save for offline is still the page
  on disk, and its version does not move with what one reader has read. The rules for
  the check ride in with the marks (`toc-read.css`), because a portion cut before today
  carries none. This amends "A contents page is a page of its own" (2026-10-09), whose
  carve-out keeps the parasha's corpus on its own page: it keeps its page, and gains the
  checks. The desk's contents page was tried and not taken: it names a portion's aliyot
  chapters and its rows by the chapter they open in.
- **A chapter read in part wears a dot.** On the map a chapter with some of its verses
  read and not all has a dot in the middle of its square, in the check's colours (ink
  on the pale steps, the card's tone on the two deep ones), and its card says "You've
  read 11 verses of it". The check still means the whole chapter, and a square is never
  dotted and checked at once. The legend says Part read. `/tanakh-map.json` names these
  chapters with how many verses (`partly`).
- **The year's ticks fill by the aliyot finished.** Each portion's tick fills from its
  start by the share of its aliyot the reader has finished, in leaf (§4, progress), and
  in leaf's cut for ink on this week's ink tick; pointed at, its line says "3 of 7
  aliyot read". The share is of the portion's own reader, by its document and its
  sections (`portions`, as [finished, aliyot]). Signed out nothing is filled.

What it does not overturn: a chapter is still read only when every verse is, in whatever
texts, the book's own reader among them; a contents row and a tick count the portion's
own reader only, so verses read inside the book of Genesis mark the map's chapters as
before and fill no tick; and nothing about a reader is baked into a file.


### Doors, Today and Next up, per language — 2026-12-02

targum-internal#777, steps 2–5, decided in outline by David on 2026-12-02 (the language
switch means the language you are learning; a text sits on every shelf it teaches). The
layout below was judged on screenshots and accepted by David the same day; the Library's
look was then redone as "books on the ground" (the entry above), which sets the doors one
line high.

- **The Library's doors are cards, not pills.** "Browse by kind:" and its row of pills
  become the Beit Midrash's door cards (§13: raised by their shadow, the Hebrew name in
  the reading face, the name and the count in the chrome's), four to a row at a desk, over
  the shelves. On a phone they are one row that scrolls sideways, snapping a door to the
  gutter, so the shelves stay near the top (David, 2026-12-02). No accent: the doors are equal places. Hebrew keeps a
  last door, Jewish texts (`#bm`), because Halakhah, Thought and the targums have no
  other door.
- **Aramaic's doors are lists of their own** (`#see/door/<door>`), since the Beit Midrash
  is Hebrew's tree, except the Talmud's, which opens the Bavli at `/daf/Berakhot/2a`.
- **Today is a strip of small cards over Continue**, under a label rather than a title,
  so Continue stays the page's head (§12, "The boards are the desk"). Each card is the
  cycle's name, today's place in the reading face and the same in English, muted; the
  whole card is the press. The Daf Yomi's opens `/daf/yomi`.
- **Next up stands in the one card's place**, at a desk beside the shelf and on a phone
  straight after Continue. One block a path, split by a hairline: its name, the set and
  "4 of 11 read" over a leaf meter (§4: green is progress), the next text with Read, and
  "After this". The first path's Read is the card's one filled press; the second's is
  tonal. The level is said at the card's head, and for Aramaic, which has no scale, the
  words known.
- **A mix is said where the kind would be.** On a shelf in another language a text's kind
  gives way to what it teaches there: "Gemara · its Hebrew: Mishnah and baraitot",
  "Hebrew text, with Aramaic". Onkelos beside the Torah on the Hebrew tree says nothing
  new: it has no Hebrew in it.
### The arrows walk the words beside the text — 2026-12-03

David, 2026-12-03: "I should be able to use the right and left arrows to scroll through the
rashi and tosefot", and the same on a portion with Onkelos and Rashi. ← and → walked the
text's own words only; a commentary's could be tapped and never walked.

- **Every word on show is in the walk.** Onward is still the words not finished with, each
  once; back is still every word. A companion turned off is not walked, nor a margin not
  on the screen (a phone's sheet, shut). From the Aramaic side (`lead=arc`) Onkelos is
  walked and the Hebrew under it, which takes no tap, is not.
- **Under a verse, a verse at a time**: its Hebrew, then Onkelos, then Rashi, then the
  next verse. They stand together, and shnayim mikra reads them so; all the Hebrew first
  would walk away from a commentary on the screen and come back to it pages later.
- **On the daf laid out as print, a column at a time**: the Gemara, then Rashi in the
  inner margin, then Tosafot in the outer, then Steinsaltz where his panel is open. The
  margins flow as printed, apart from the lines they gloss, and a column read down is how
  the page is read. On a phone the margins are a sheet, walked while it is open, in the
  order it shows them: Steinsaltz, then Rashi, then Tosafot, after the line's Gemara.
- **A tap is where the walk goes on from**, in any column. So is opening Steinsaltz on
  a line (its number, or its mark on a phone): the next ← is his first word (David,
  2026-12-04, "the arrows are not working in it"). Last in the order, he was otherwise
  reached only after the whole Gemara and both margins.
- **`[` and `]` jump to the stretch before or after**: the next column on the daf, the
  next companion under a verse. Read by the key's place, which a Hebrew layout mirrors.
  Not Alt with an arrow, which is the browser's Back and Forward. Said in the Keys card.

### The Bavli is an amud a page, with a strip under the bar to walk it — 2026-12-02

David, 2026-12-02: the whole Bavli, prebuilt on the laptop and shipped as a corpus the
way the Torah portions are; one amud a page; sourced notes only. What the page adds, and
where it departs from what is written above:

- **A strip under the bar**, the weekly's sections strip (`.parts`) holding the daf's
  controls: the amud either side, a tractate (its Hebrew name, Sefaria's order), the daf
  and its side as a `.seg`, Open, and the Daf Yomi. Not new chrome: the bar's own drawn
  chevrons, the `.seg`, the tonal press. It lies in the text's direction, so in Hebrew
  the next amud is to the left, and on a phone it is two rows rather than a strip that
  scrolls sideways, because every control in it is pressed.
- **Shift with ← or → turns the amud.** Plain ← and → walk the words in every reader
  ("the whole of the navigation", `reader-rest.js`), and the daf keeps them. talmud.dev
  turns the page on the bare arrows; here that would take the word walk away from the
  one text where it matters most. Said in the Keys card.
- **The Daf Yomi is worked out, not fetched**, on the reader's own clock in the page and
  the box's at `/daf/yomi`. A day whose daf has no Gemara in the corpus (Shekalim's
  twenty-two, Kinnim's three, Middot's four) opens the first amud after it that has
  one, and the button's title says which daf the day is.
- **Shekalim is not in the corpus.** The Vilna prints the Yerushalmi's, and Sefaria files
  it under the Jerusalem Talmud, not the William Davidson Edition.
- **The Gemara's Hebrew is marked by rule beyond the hand table** (`talmud.hebrew`): the
  Mishnah from its head to the Gemara's; a baraita a formula opens, and the Hebrew that
  goes on after it; and, David's call the same day, any segment plainly Hebrew without a
  formula, five Hebrew function words or more. Never a segment with one Aramaic function
  word in it. Against the hand table: precision 100%, recall 69.6% (16 of 23), held as
  floors by the tests. Where the hand table has an amud, it is still the word there.

### Aramaic's Alpha is a reader's, not a speaker's — 2026-12-02

**Decided by David, 2026-12-02.** Alpha ("A badge is a promise,
checked", 2026-10-12) was written for spoken modern languages: the chat talks it, a voice
reads it, David reads ten texts as a learner. Aramaic can meet none of the three as
written, and two of them it must not meet. Nobody has spoken this Aramaic for a thousand
years, a model never writes it ("Aramaic is never written by a model", 2026-10-25), no
reading tradition has been chosen for a voice, and David does not read it. Held to the
standard as written, Aramaic is Experimental for good, however well a reader is served.
This entry gives it an Alpha of its own: what a learner of a language that is only read
can be promised.

- **Kept as written:** every hard spot on its list covered, lemma floors, a ladder of
  levels (the climb of Targums, with no CEFR letter), the shelf's text floors at every
  level, and a known-issues list.
- **The chat explains, and quotes only the text.** In place of "the chat talks it":
  Aramaic is never a language the chat converses in (#284 stands), and a reply about an
  Aramaic text is in English, with every Aramaic word in it quoted from the text the
  reader has open. A reply carrying an Aramaic word the text does not have is not shown.
  That check is what earns the line (`stages.QUOTES_ONLY`). Built 2026-12-03
  (`chat/quotes.py`): the Aramaic conversation is told to explain and quote, and every
  run in Hebrew letters in a reply is held as it streams and compared, points off, with
  the open text, what the reader and targum's tools put in the conversation, and the
  shelf's published text; a run of two words or more must stand there in that order, one
  word must stand there at all, and a run that does not is taken out and replaced with
  "[…]" before the reader sees it, and logged. The words that are not shown are the
  unsourced run, not the whole reply. Hebrew is held to the same check, since no rule
  tells a Hebrew run from an Aramaic one reliably: a gloss is in the reader's language.
  An explanation names pieces of words, and those are not Aramaic of the model's own
  (2026-12-04, after the first live run took "the prefix לְ" and the stem וְאַרְע out of
  real replies): a run of single letters, a prefix letter or ו with one more, קא, די and
  ית, a pronoun or state ending a word in the texts ends in, and a piece of three letters
  or more that begins or ends a word of the turn's own texts (not the whole shelf) are
  kept. Any other word the texts do not have, and any run of two words or more not in
  them in that order, is still taken out.
  The line holds while the check's eval holds its floors (`quotes/arc-quotes`, every
  invented run taken out, every sourced one kept, and every explanation kept).
- **A recording where a licensed one exists, otherwise none, said plainly.** In place of
  "a voice reads it": the voice targum synthesises lists no Aramaic, and a Hebrew voice
  reading Aramaic would say the letters in the wrong language. A recording counts where it
  is licensed for the shelf and is an Orthodox recording by a man ("Sources for Jewish
  texts are Orthodox Jewish, and the chanted Torah is withdrawn", 2026-12-01). Where none exists, the page says so where a
  voice would be, in a line of its own (`stages.UNVOICED`), not by silence. Written
  2026-12-03: "No recording of this text yet.", where Listen stands in the bar and under
  Listening in the menu, on every Aramaic text with no recording.
- **The shelf asks no recordings until a source exists.** Its text floors stand (36 a
  level for Alpha), and its recording floors are 0 at every level (`Bar.recordings`), since
  no licensed Aramaic recording is known. The day one is found, this line comes back to
  be read again rather than the floor rising by itself.
- **The read-through is ling-arc's, or a reader David names.** In place of David: ten
  texts end to end, A1 to B2 and up, filed with the date and the ten named, in
  targum-internal `languages/arc.md`, and the reader named in the record
  (`Record.reader`). A reader David names is added to the bar by a commit beside this
  line.

The bar is `stages.BARS["arc"]`, and `tests/test_stages.py` holds Aramaic to it as written
here: talking it fails the bar rather than passing it. Beta's criteria are not touched;
Aramaic is a long way from them, and a reader's Beta is a decision for later. The badge
does not move by this entry: `DECLARED` stays Experimental until the facts earn Alpha.

### Aramaic is placed by its words alone — 2026-12-02

On Aramaic's path to Alpha (2026-12-02). A text's level is placed by two measures, the
share of words a reader looks up and the words per sentence, against the weekly's
ceilings ("A badge is a promise, checked", 2026-10-12). Every Aramaic row on the shelf
stood unmeasured, so the Aramaic shelf counted 0 at every level. Measured, the second
half did not measure sentences. The shelf's Aramaic is printed without punctuation, so the
splitter's sentence is a verse: Onkelos's narrative came out at 13 to 15 words a
"sentence" and the Talmud's passages at 28 to 75. Against Easy's ceiling of 9.5, not one
verse of Onkelos could be Easy, and the Torah a reader already knows by heart would start
at B1.

- **An Aramaic text is placed by its share alone**, against the same ceilings as every
  language (Easy at 15, Simplified at 20), and A1 is Easy and short, as everywhere
  (`levelmap.BY_SHARE`). The share is counted on Aramaic's own list (2026-10-25), and it
  orders the sets the way the climb does: Onkelos's passages 4 to 21, the prayers 9 to
  35, the Targum of Ruth and Jonah 13 to 26, the Talmud's stories 34 to 49, its baraitot
  45 to 67.
- **Too short to say is still too short.** A passage under a hundred words is not placed
  Native, as in every language, so eleven short Talmud passages stay unmeasured.
- **Nothing else moves.** The reader's own Aramaic level is still the climb of Targums,
  with no CEFR letter ("Aramaic climbs from Onkelos to the daf", 2026-10-25), and a passage
  is on none of its rungs: a rung is a whole body of Targum. What the levels feed is the
  Library's level filter and the stage standard's shelf floors.
- **What was measured is written by a command**, not by hand:
  `scripts/measure_difficulty.py --language arc --write` gives each Aramaic row its share,
  its verse length and, where it was filed without them, its running words.

### The daf is laid out as Vilna printed it, with Steinsaltz beside each line — 2026-12-01

David, 2026-12-01 (targum-internal#775), on the daf's design and its first build,
Berakhot 2a–2b. Five calls, and what they amend.

- **The Gemara on the daf is the William Davidson Edition's, under CC BY-NC.** It amends
  "The daf is still public domain only" in "Gifts keep targum free" (above, the same
  day). The Vilna OCR (#192) is not needed for it. Rashi and Tosafot stay the Vilna
  Edition, public domain, and Rabbi Steinsaltz's Hebrew explanation is the same edition's,
  CC BY-NC. One licence does travel over a daf, and it is the commons' own.
- **Pointed by default, with the vowels switch to unpoint it.** It amends "The Gemara is
  unpointed, as it was printed" in "The daf is the Gemara" (2026-10-25), written while
  the only pointed Gemara was out of reach. The pointing is the edition's, never a
  model's: nothing guesses a mark the edition lacks.
- **The margins flow as printed.** On a desk each amud is laid out by daf-renderer
  (vendored, MIT): the Gemara down the centre, Rashi in the inner margin and Tosafot in
  the outer, wrapping as Vilna wraps them. It amends "each beside the passage it comments
  on" in "The daf is the Gemara". What stood in for adjacency is a link: a tap in a
  comment lights the Gemara words its catchword quotes, matched by rule (its opening
  words up to the dash, against the longest run of the line's words they spell). On a
  phone the Gemara is the spine, as before, and a line's comments open in a sheet.
- **The commentaries are set smaller than the Gemara, as print sets them.** Hebrew below
  Hebrew, never Hebrew below Latin: "never scale Hebrew down" (§5) is about the two
  scripts' parity and holds.
- **Steinsaltz stands beside the line asked about.** A line's number opens his Hebrew and
  the edition's English for that line: a column at the end side on a desk, which the page
  makes room for and is laid out again beside, and a sheet on a phone. Nothing else
  opens it, and it names the line by its address (2a:6).
- **The Gemara's meanings are Steinsaltz's own words.** His bold literal spans, paired
  with the Hebrew's bold runs by rule where the two agree, and a hand table for the
  commonest misses, each line a run of words inside one of his bold spans. No model
  writes a meaning, nothing is bought, and nothing is taken from the cache: a Gemara
  word with no meaning from these says so (`annotate.talmud_meanings`). Measured on
  2a–2b, the Gemara's words with a meaning go from 23.1% (the hand table built from
  Onkelos) to 47.9%.
- **The Mishnah on the amud is Hebrew**, from its print head to the Gemara's גמ׳, and its
  words open the Hebrew card and go to the Hebrew list, as "One page, two cards" asks.
  So do Rashi's and Tosafot's: a commentary beside a text in another language files its
  words in its own language's list, as Onkelos's do beside the Torah.
- **The moves lens is built** ("Aramaic's lenses"), on the key `q` (`o` was already
  Source only, so it never reached the lens), and the daf shows it on a second read as
  every lens is shown. Its moves are `annotate.aramaic_moves`'s, the hard spot's, scored
  against the William Davidson English (2026-12-02).

### Sources for Jewish texts are Orthodox Jewish, and the chanted Torah is withdrawn — 2026-12-01

David, 2026-12-01: "We want only orthodox jewish sources." Whatever a reader of a Jewish
text sees or hears beside it (a recording, a translation, a word's meaning, its grammar)
comes from an Orthodox Jewish source, however open another source's licence is.

The first thing it takes off the page is PocketTorah's chanting of the Torah and the
haftarot, which many volunteer readers made, women among them. It is withdrawn
everywhere and at once: `recording.index` reads no PocketTorah recording, so no build
attaches it; `targum parasha leyning` refuses; `serve` refuses every `chanted-NNNN.mp3`;
and a portion's page already cut is served without its Chanted/Spoken switch, its
PocketTorah credit or its chanting in the page's data (`withdrawn.py`), so a deploy
withdraws it with no new cut. The spoken reading, Rabbi Dan Be'eri's, stays and is the
reading a portion opens on. The chanting comes back only as an Orthodox recording
chanted by men, under a licence targum may use.

### The English beside a Jewish text is an Orthodox translation, or none — 2026-12-01

David, 2026-12-01: only Orthodox Jewish sources (targum-internal#774). The English beside
a Jewish text on the shelf is an Orthodox translation, and where none fits under a licence
the shelf may serve, the text has no English rather than another one:

- the Prophets and Writings Metsudah and Silverstein leave read the Koren Jerusalem Bible
  (CC BY-NC), in place of JPS 1917;
- the Mishnah reads the William Davidson Edition, Silverstein's Mishna with Bartenura or
  Sola and Raphall, tractate by tractate, in place of Kulp's Mishnah Yomit; twenty-two
  tractates have none of them;
- the Mishneh Torah's Gifts to the Poor and Rest on the Tenth read Touger, in place of
  Meszler and the Community Translation;
- Targum Jonathan on the Torah and on Isaiah have no English, since Etheridge and Pauli
  were not Jewish and nothing Orthodox covers them.

A text with no English opens on its own text alone, with its words to tap and their
meanings, and no English column (`catalogue.english_withheld`): a Sefaria row whose
`translations` is empty says so. Nothing is bought for it, at a press, at a seed or at the
reader's asking for the next chapter, since a machine English is not an Orthodox source
either; building it costs nothing. `targum english` brings every built copy into line
with the catalogue's English, so a reader never shows an English its credit does not name.

### Meanings for Jewish texts come from Orthodox Jewish sources — 2026-12-01

David, 2026-12-01: "We want only orthodox jewish sources." A Tanakh word's card said what
the word means from STEP Bible's brief lexicon (Tyndale House, Cambridge; targum-internal
#510), a Christian scholars' work. It is gone, from the cards and from every credit.

- **Klein replaces it.** The brief meaning on a Tanakh word's card is the first sense of
  its entry in Rabbi Dr. Ernest Klein's *Comprehensive Etymological Dictionary of the
  Hebrew Language* (Carta Jerusalem, 1987), which Sefaria publishes under CC BY-NC
  (`annotate/klein.py`). The commons takes CC BY-NC ("Gifts keep targum free").
- **Cut by rule, never written.** Only the first definition is kept, cut to a word or two
  by rule; a model writes none of it. targum's hand fixes and the note of what it changed
  are one file, `annotate/klein_changes.tsv`, linked from the credit as the licence asks.
- **Nothing rather than a guess.** Where Klein files two entries under one spelling and
  the tagging cannot say which, the card does not take either; it falls back to what it
  had before the brief meanings, as it does where Klein has no entry.
- **The same rule for what comes next.** A lexicon, a translation, a recording or grammar
  data for a Jewish text is from an Orthodox Jewish source, or it is not added. Where a
  source's standing is not clear, David decides.

### From the Aramaic side, Onkelos is the text — 2026-12-01

David, 2026-12-01 (targum-internal#770). A portion opened from the Aramaic side read the
Hebrew at full size, with Onkelos a small companion under it. For somebody who came to read
Aramaic, the text they came for was the footnote. This amends the companions' rule (#414)
for that one door.

- **Onkelos alone.** Opened from the Aramaic side, a portion shows Onkelos at the verse's
  size, face and ink, with no name over it. The Hebrew, the translation and the other
  companions are not on show. Headings stay as they are.
- **The Hebrew is one tap away.** The verse number shows that verse's Hebrew under the
  Onkelos, a step smaller and quieter, and hides it again. It does not jump to the verse.
  The Hebrew shown is there to compare against, so its words take no tap. Onkelos's words
  are tapped as before, into the Aramaic list (#202).
- **The door decides, not a switch.** The Library's Aramaic side (its portion rows and
  Onkelos on each of the five books) opens the portion with `lead=arc`. `/torah/` carries
  it to the reader, and the reader carries it to every page of the portion. Every other
  door opens the portion as it always has. There is no new control.
- **Shnayim mikra is unchanged.** It lays out its own readings, Onkelos among them, so
  none of this applies while it runs.

### Gifts keep targum free, and a gift unlocks nothing — 2026-12-01

David, 2026-12-01 (targum-internal#759, #760). targum becomes a free commons for Jewish
studies, funded by gifts, with no entity until it has traction. It amends "The plans page
is the one place money shows" (2026-10-09).

- **A Support link has two places:** the foot's targum column ("Support targum") and a
  short section on /about. It goes to the address in `TARGUM_DONATE_URL` (Buy Me a
  Coffee). With no address set, neither is drawn. Only an https address is drawn.
- **Never in a reader.** The foot is not part of a reader, and nothing else draws the
  link, so a reader still loads and links nothing new.
- **A gift unlocks nothing.** No account remembers it and nothing reads it. The
  NonCommercial texts on the shelf are the reason: a gift that bought anything would make
  reading them part of something sold.
- **Sefaria and siddur editions under exactly CC-BY-NC go on the shelf** (`sefaria.COMMONS`),
  beside the public-domain, CC0 and CC-BY ones. The refs those fetchers serve are all
  Jewish texts, so no other shelf opens. CC-BY-NC-SA, ND and an unknown licence stay out.
  The daf is still public domain only: a daf is one object, and one licence would travel
  over all of it.
- **Onkelos is Torat Emet's** (targum-internal#758). Sefaria renamed the edition the
  shelf was built from and relabelled it CC-BY-NC on 2026-12-01. The text did not change,
  and the catalogue now credits it so (`scripts/relicense_onkelos.py`).

### Continue is for unfinished reading — 2026-11-20

David, 2026-11-20 (targum-internal#695, #703 P2-16): **a text the reader has finished
leaves Continue.** Continue is where to pick up, and a finished text has nowhere left to
pick up; it said "Pick up at chapter 4" over a text finished at chapter 4 of 4. Finished
is what the shelf's row already says Finished: every part read, or the whole marked done.
There is no "Read again" card. The text stays on the shelf under it, and the shelf opens
it. With everything finished Continue is not drawn and the one card says "One to try
next", as it does for anybody with nothing in progress. "Nothing here yet" is still only
for a reader who has opened nothing.

### The portion page says what it lacks, and is finished on three calls — 2026-11-19

David, 2026-11-19, on the three questions of the portion page's finish spec
(targum-internal#409, slice 3):

- **Rashi on Exodus is said to be coming.** Until December's rebuild puts Rashi back on
  Exodus, an Exodus portion says "Rashi on Exodus comes before Shemot." under its aliyot.
  It is read off the built reader, so the line goes by itself when the rebuild lands. A
  reader who had Rashi on Genesis looks for it, and a missing column with no word is a
  fault they cannot tell from a bug.
- **Ki Tavo at 1.74 s still closes the speed line.** His 2026-10-21 acceptance of the
  longest aliyah's first tap stands for §14's line 5 on the portion reader.
- **The portion page is not saved offline; its readers are.** The page is a list of
  addresses, and every reader on it can be saved for offline. Opened offline, the page is
  the browser's own offline page, as every desk page that is not saved is.

What the page draws with them: Download PDF in words beside its glyph, never the glyph and
a tooltip; each aliyah's number said inside its row for a screen reader; "Read it again
from aliyah 1" once every aliyah is read; one line where a reading has no chanted
recording; "Not ready yet" on a row with nothing built behind it, never a link to a 404;
and Subscribe saying when it is still saving past three seconds, when it did not go
through, and when it was pressed offline.

### The yardstick figures reach the reader's own model — 2026-11-18

David, 2026-11-18 (targum-internal#750): a reader asking their own model "how much
Hebrew do I understand?" gets the measured answer, not a guess. A new tool,
`how_much_i_understand`, under the `record` scope, read only, hands the model what
"How much Hebrew you understand is measured on a fixed yardstick" (2026-10-30) measures.

- **Facts, never a forecast.** For each yardstick with a snapshot it sends the
  percentage, the same figure Your Progress shows; how many of the list's 1,000 and 2,000
  commonest words are not known yet; and what knowing the next 500, 1,000, 2,000 and
  3,000 of them would make the figure. For the list a model names, or news when it names
  none, it also sends that figure by week, the latest 26 weeks, and the 25 commonest
  unknown words, each with every meaning held for it and its place on the list. And the
  words marked known in the last 30 days.
  "If you learned the next 1,000" is arithmetic on a fixed list. "In two months you will
  be at" is a promise, and targum makes none: a model may estimate from the pace, and is
  told to say it as an estimate.
- **No level.** The tool says no rung or letter, as `my_progress` does not.
- **Hebrew only** until other languages have yardsticks of their own (targum-internal#752).
  Another language's answer says it is not measured, never 0%. *(Since 2026-11-19,
  targum-internal#752: Russian and French are measured on their own conversation and news
  lists, filed `ru:` and `fr:`, once a list of theirs is on the box; until then they are
  still not measured. A reader learning several languages is measured in Hebrew where
  they learn it, else in the first of theirs that has a list, and a model may name the
  `language` it asks about, so a reader of Hebrew and Russian can be answered on
  Russian too. 2026-11-20, qa-claude on targum#1343.)*
- **The 25 words are a short list on purpose.** They are the next words worth learning,
  sent with every call that names a list, and with news alone when none is named, so the
  answer stays small.

### The back office counts paying readers by source tag — 2026-11-18

2026-11-18, David: paying readers by source tag, for the go/no-go. The go/no-go on
2027-02-18 asks how many readers pay their own money, per channel. Under "Accounts from"
on Waitlist, "Paying from" gives each tag's paying readers as "n of m" against that line,
paying meaning `plans.subscribed` holds today. A comped beta reader is not paying and is
counted on a "Comped from" line of their own; a comped reader who also pays is paying.
Tags fold into other as the line above does, no tag reads as unknown, the operator's
addresses are counted nowhere, and each line shows only once somebody is on it.

### The back office is an overview, a list of readers and a page each — 2026-11-17

David, 2026-11-17: the back office "requires scrolling forever" and is "super
disorganized". This replaces "The back office is four tabs" (2026-09-28) with pages of
one desk screen each: **Overview** (what needs doing, who is active, the funnel as "n of
m", spend against $40 a day, languages, each figure against yesterday and the same day
last week), **Readers** (one table, last seen first), a **page for each reader**, then
**Waitlist**, **Traffic**, **Shelf** and **Operations**. A library text is named on a
reader's page; a text the reader brought never is. Nothing else a reader wrote, kept or
noted is shown, under clauses 3.2, 3.6 and 3.7 as amended the same day. Write stays a
mailto, so nothing new is stored. An unconfirmed waitlist address is deleted after
thirty days. Operator and test accounts are counted nowhere.

### /plans alone loads Paddle's checkout script; no reader page, and no other page, loads anything from another site — 2026-11-17

David, 2026-11-17. It amends "Payments are Paddle's, by a hosted checkout" (2026-11-15),
whose redirect needed an approval Paddle gives sparingly. A pay press still makes the
transaction on targum's own server and comes back to `/plans`; that one view of `/plans`,
after the press, loads Paddle.js from Paddle's own CDN and opens Paddle's checkout over the
page, in Paddle's frame. Its policy names Paddle's script, the checkout's frame and
Paddle's checkout service, and nothing else; `/plans` before a press names none of them.
Every reader, every saved copy and every other page keep the rule of 2026-10-30: nothing
from any other site.

### The shelf grows by itself, inside a month's credits — 2026-11-17

**Approved by David on 2026-11-17** (drafted by ops): the channels Wandering French and
Nathalie FLE, a cap of 120 credits a month, and the timer enabled at a deploy. The code
is armed by hand there (`deploy/README.md`, "The shelf grows by itself"): deploy.sh does
not install `deploy/targum-grow.service`, and the round does nothing until targum.env
names the language and the cap. It closes French Beta's two ops gaps (`stages.GROWING`, `stages.BUILDS_UNATTENDED`): every
French video on the shelf was found by hand and built on the box by somebody running
`systemd-run` as targum.

This is the third press that is not a reader's, after the scope (2026-09-22) and a
subscription's monthly cap (2026-10-09), and it follows the cap's shape. The difference
is whose money: a subscription spends the reader's credits on the reader's consent, and
this spends targum's on David's.

- **The sources are the catalogue's.** A collection in the private catalogue that names a
  YouTube `channel` and says `"grows": true` is a source, in its members' language.
  Choosing a channel is the read: nothing about which channels is in this repository, and
  the model never chooses one.
- **Only what the channel's own licence field says is Creative Commons**, with a track
  somebody wrote in the language, ten minutes or less, so one part, not music and
  past the screen. Nothing is transcribed: no track, no build.
- **Every build is one job through `Library.claim`.** A job of kind `grow`, quoted by
  `Library.prepare` and pressed through `Library.press`: targum's to pay (`gift`), held to
  the box's daily ceiling. There is no second path to the rails.
- **The cap is David's, in credits, a month.** `TARGUM_GROW_CREDITS` in targum.env, set by
  hand on the box, never by a model; the month's use is the `grow` job rows' own seconds,
  so there is no second counter, and a build that failed with its claim kept counts. At
  most three presses a day, built or not, and one round at a time. A quote that does not
  fit waits for next month.
- **Beside the server, never in its place.** The round is its own process on the
  server's database, so it makes a side `Library`: the same press, claim and worker, none
  of the server's start-up recovery or sweeps, which would fail the readers' builds the
  server has in hand.
- **Nobody reads a grown video before it is on the shelf**, as nobody reads the weekly
  before it goes out (2026-09-17). It is credited to its channel under the licence the
  field grants, and `targum grow drop` takes one down and keeps it down.
- **Off unless both are set.** `TARGUM_GROW` names the languages and the cap must be above
  nothing; either unset, a round says what is off and spends nothing.

### French object pronouns are practised by their role, and the antecedent waits — 2026-11-16

David, 2026-11-17 (ling-fr's draft, approved as written), French's third practice toward
Beta, under "A practice for every hard spot" (2026-10-13).

- **One question: "What is it to the verb?"** It is asked of an object pronoun the card
  names a role for. The answers are the card's own words: direct object against indirect
  object, and *en* ("of it / some") against *y* ("there / to it"). A reflexive is never
  asked, because *se* is always one.
- **The form decides the kind.** *Le*, *la*, *les*, *lui*, *leur*, *en* and *y* say their
  own role, and their rule names the form. *Me*, *te*, *nous* and *vous* can be either,
  and only the verb tells: that is the hard kind, and its rule says the verb takes its
  object directly, or takes the person with *à*. A role the form rules out (*le* as an
  indirect object) is the tagger's slip, and it is not asked.
- **A reflexive is never asked, whatever the tagger says.** *Me*, *te*, *nous* or *vous*
  after a subject of the same person in its clause (*je me lève*, *nous nous voyons*) is
  reflexive, even where the tagger gave it Obj or Iobj.
- **What the pronoun stands for is not asked yet.** The card does not say it until
  `model_lemma.ANTECEDENT_PRECISION` is measured at 0.9 or better on the hand-written set
  of 150 (targum-internal#264). The practice says no more than the card. The spot is the
  role until then, and the antecedent question joins it when the measure does.

### French register is practised as formal or informal, and who *on* is — 2026-11-16

David, 2026-11-17 (ling-fr's draft, approved as written), French's second practice toward
Beta, under "A practice for every hard spot" (2026-10-13) and D5's "register, not error"
(2026-11-05).

- **Two questions on one spot, each the card's.** A negation is asked "Formal or
  informal?", with a negation said without *ne* against one said with it. An *on* is
  asked "Who is on here?", with "“we”" against the card's own open line, "people in
  general, or “we” in speech".
- **Nothing is claimed past the rule** (`annotate/french_register.py`, the card's rules).
  An *on* is asked only where the sentence says it is "we". An open *on* is never asked,
  because "we" may be right of it too (*On va au cinéma ce soir ?*), and it is not counted
  as a meeting. It is shown only as the line where the other answer is right. The formal
  clause is given only where the rule is sure of it.
- **A *jamais* after *que* is not asked as a dropped *ne*.** There it is often "ever",
  with no negation at all (*le meilleur film que j'aie jamais vu*).
- **Hard is the spoken kind:** a dropped *ne*, and an *on* the line makes "we".
- **The rules are read again for the practice, never stored.** A negation said with its
  *ne* is found by the same clause rules (`ne_kept`).

### A text under a NonCommercial licence stays free to read — 2026-11-17

David, 2026-11-17. Finds under CC BY-NC and CC BY-NC-SA may join the shared shelf (they
already clear `promote.clears`, which reads NoDerivatives first and lets NC through), and
a NonCommercial text must stay readable without a plan: the licence bites on the
offering, and reading it may not be what the plan sells. It amends "Free and Plan,
behind a switch" (2026-10-09) and "Signup opens before payments, and the beta is comped
to Plan" (2026-11-15).

- **With plans on, building a library text whose own licence is NonCommercial never
  needs a plan and never comes out of the month's credits**, on Free or on Plan. A library
  text is a catalogue row, a weekly, or a find that joined the shelf, built from its own
  source, a web address exactly as written. NonCommercial is `licensing.noncommercial`:
  a Creative Commons NC deed (CC BY-NC, CC BY-NC-SA) read by the same `verdict` and the
  same words that `clears` asks for, so CC BY-NC-ND is not one and an ad-hoc "NC" or
  "non-commercial use only" is not one either. The quote says "Uses none of your
  credits" for it. David confirmed on 2026-11-17 that the 300-word cap stays.
- **It is still a press, and still claimed.** The money rails and the box ceiling hold it
  through `Library.claim` like every build, and anything paid done with the text after
  it is open (a voice, a chat turn, meanings bought) is metered as ever.
- **The word list is not reading.** A free reader at 300 words being learned still opens,
  reads, hears and taps every NonCommercial text; only a 301st word is refused, as on any
  text.

What it does not overturn: an upload of the reader's own is never a library text, a gift
is targum's and unchanged, and with plans off nothing changes for anybody.

Amended 2026-12-01 ("Gifts keep targum free, and a gift unlocks nothing"): a Sefaria or
siddur edition under exactly CC-BY-NC is a library text too, so the Jewish shelves take
NonCommercial editions under this rule.

### French past tenses are practised as the card names them — 2026-11-16

David, 2026-11-17 (ling-fr's draft, approved as written), French's passé composé against
imparfait toward Beta, under "A practice for every hard spot" (2026-10-13).

- **One question: "Which past is it?"** The answers are the card's own names, passé
  composé and imperfect. The rule is the textbook line for the right one: "The passé
  composé tells what happened and was done", or "The imperfect tells how things were, or
  what was going on."
- **Asked only where the card names it.** The passé composé is a past participle whose
  auxiliary, *avoir* or *être* in the present, stands within four words before it in its
  clause, with no stop between. That is the card's own reach (`compoundLine`). The
  passive (*être* with a verb that does not take it), the pluperfect, the past
  subjunctive and the past conditional are not asked. The imparfait is a finite verb the
  card calls imperfect, unless it is the auxiliary of a pluperfect.
- **Narrower than the card in two places.** Only an adverb, a particle or a pronoun may
  stand between the auxiliary and the participle, so a participle used as an adjective
  after a noun (*j'ai les yeux fermés*) is not asked. The card's own reach
  (`auxiliaryBefore`) still names that one passé composé, which is a follow-up for the
  card. And an imparfait after a hypothetical *si* (*si j'avais le temps*) is not asked:
  it says what is not so, and "how things were" would misexplain it.
- **Only on a text whose tenses are apart** (`model_lemma.tenses_apart`). A text read by
  prompt 2, or one still holding prompt-2 readings, calls the imparfait "past", so it
  offers nothing. Re-reading it would spend, and nothing here does.
- **Hard is a verb of being, having, knowing or wanting** (*était*, *a su*), where
  English says both pasts the same way.

### French chat evals are learner lines and a rubric — 2026-11-17

David, 2026-11-17 (ling-fr's draft, approved as written), French's "chat evals in the
language with floors" toward Beta, under "A badge is a promise, checked".

- **What is measured is the recast**, the line of record. Forty-two learner lines,
  hand-written (`evals/chat-fr-cases.jsonl`), are sent one each as the reader's turn to
  the French contract. Fifteen are correct, five are spoken French right in its register,
  and twenty-two carry an error of a kind the contract names, one of them a spoken line
  with a mistake of its own and one a mixed line whose fix keeps the dropped *ne*.
- **No model judges.** Each reply is read by the contract's own parser and held to a
  rubric (`chat/rubric.py`). A right line is said back with no `~ ` line, and a woman's
  agreement is kept. A spoken line (*je sais pas*) is said back as written, with no `~ `
  line, because register is not an error (D5): putting the *ne* back is a correction
  made silently. A wrong line is fixed in the recast, with a `~ ` line shown under it.
  A `~ ` under any line of a two-line recast counts as shown.
- **The floors come before the first run.** Four are ceilings of nought, taken from the
  contract and D5: no `~ ` on a right line, none on a register line, no register line
  changed, no woman's line turned masculine. Three are rates that ling-fr proposes for
  David to confirm or move with the first run: 85% of errors fixed, 80% of them with a
  `~ ` line shown, and 80% of correct lines said back as written.
- ***Faire sens* stays a case.** It is common in speech and the press. But the Académie
  lists it as an anglicism, written French a learner is taught says *avoir du sens*, and
  the French contract names it as a calque not to write. A recast is the model line, so
  it should not carry it.
- **The stage table reads the ledger, today's ledger only.** French counts as having
  chat evals once every floor on `fr-cases` has a row from the contract's run, and the
  newest of each holds (`stages.CHAT_EVAL_SETS`). A row counts only where it was scored on
  the case file as it stands (its `gold=`) and at today's chat model, so a stale run
  cannot keep French green. Hebrew stays named by hand.
- **The run spends**: forty-two calls at the chat's model, about $2.05, at most $2.42. Run
  bare, the runner only prices it; `--spend` is what calls the model. It is not run until
  David approves it.
- **The first run, 2026-11-17** ($1.78, David's go). Two of the five spoken lines came back
  "corrected", with a `~ ` line: *je sais pas* as *je ne sais pas*, and *j'ai jamais vu ça*
  as *je n'ai jamais vu ça*. Every other line held: no correction on a right line, no
  woman's line turned masculine, 19 of 20 errors fixed (*j'ai visité mes parents* was kept).
  The contract now says spoken French is register, kept as written, and that the full
  negation is for its own lines. It also says a spoken line's own mistake is still
  corrected, and that a line with both keeps its register (*j'ai pas allé* becomes *je suis
  pas allé*). It names the visiting-people calque too (version 2,
  `hebrew.FRENCH_CONTRACT_VERSION`). Its examples are never the eval's own lines, and a
  test pins the contract's text to its version, so an edit that does not move the version
  fails CI. Runs are recorded under the contract's version
  (`chat-contract/fr2`) and the floors hold it, so the first run is kept as a measurement
  of the contract before and held to no floor. French has its chat evals once version 2 is
  run, which waits for David.

### French gender is practised as masculine or feminine — 2026-11-16

David, 2026-11-16, the first of French's seven practices toward Beta under "A practice
for every hard spot" (2026-10-13), which it follows in every other respect: the Grammar
tab, a worked example and five items, six lines across two texts, nothing scored.

- **One question, of a noun only:** "Masculine or feminine?", on a French noun the card
  names a gender for, in a line the reader finished. The answers are the card's own words.
  Never an adjective or an article: those agree with the noun, and the noun is what a
  learner has to remember.
- **The ending decides the kind.** A noun whose ending says its gender and agrees with it
  (*nation*, in -tion) is the easy kind, and its rule is the ending: "Most nouns ending in
  -tion are feminine.", as the card says it. A noun with no such ending, or one whose
  ending says the other gender (*la plage*, in -age), is the hard kind, and its rule is
  the article it is learned with: "Learn this one with its article, la or une." The card
  stays silent on the second kind (targum-internal#263); the practice is where it is
  asked.
- **Not asked:** a lemma that is not letters and hyphens (*km/h*, *covid-19*), and a noun
  said with either article for a man or a woman (*le* or *la malade*, every noun in
  *-iste*), which "learn this one with its article" would get wrong (`practices.EPICENE`).
- **French lines are asked French spots only.** The Hebrew spots read DICTA's features,
  so a French verb or adjective is never asked its tense or agreement as if it were
  Hebrew.
- The page's note says "the parts of the language", not of Hebrew, and its empty line
  says practice is in Hebrew and French.

### The French subjunctive is practised after que — 2026-11-16

David, 2026-11-17 (ling-fr's draft, approved as written), French's subjunctive toward
Beta, under "A practice for every hard spot" (2026-10-13).

- **One question: "Subjunctive, or present?"** It is asked of a finite verb in the
  present, in a clause opened by the conjunction *que*. The answers are the card's own
  words. The rule says what each is for: "The subjunctive follows que after wanting or
  doubting, and after bien que, pour que and avant que", or "After que, what someone says
  or thinks stays in the present."
- **Only the conjunction.** The *que* must be one the tagger calls `SCONJ`, so the
  relative *que* (*le livre que je lis*) asks nothing. The verb is the clause's own: a
  full verb, or *être* or *avoir* standing alone (*que tu sois là*). An auxiliary with a
  participle is never asked, because the card names the compound tense on its
  participle. Neither is a conditional.
- **Hard is a form both moods spell alike** (*qu'il parle*, *qu'ils partent*, *qu'il
  ouvre*). It is asked only where the words before *que* decide the mood by themselves,
  and only where the tagger agrees. Those words are a closed list: *falloir*, *vouloir*,
  *douter* and their kind, or *bien que*, *pour que*, *avant que* for the subjunctive;
  *dire*, *savoir*, *penser*, *croire*, *parce que*, *pendant que* for the present. Its
  answer never rests on the tagger's reading alone. A *penser* or *croire* that is
  denied or asked as a question takes either mood, and *après que* is disputed, so a
  form spelled alike after them is not asked. A form spelled otherwise (*soit*,
  *fasse*, *vienne*) is the easy kind, asked after any such *que*.
- **The Russian keeps the card's words**, «сослагательное» and «настоящее». A Russian
  reader may take «сослагательное» for the *бы* form. Renaming it is a change to the
  card's own word, which Italian's congiuntivo shares, so it is a follow-up for both
  rather than a practice of its own.
- On the Grammar tab, the spot is listed before gender. That keeps this PR and the past
  tenses' PR from touching the same lines.

### A1 is Easy's two ceilings and short — 2026-11-15

David, 2026-11-15 (targum-internal#728), choosing option A′ of design's measurement on
the card. A1 placement ran backwards at the easy end: `level_for` put an Easy text at A1
only where it met the Easy spec in full, floors included, so a text easier than a floor
(difficulty 2 to 4, or sentences under 4 words) was placed A2, above texts harder than
it. It amends the mapping in "A badge is a promise, checked" (2026-10-12) and its
restatement in "Your level leads with what you can read" (2026-10-28, the rows bullet),
each in place.

- **For CEFR placement, A1 is an Easy text under both of Easy's ceilings and short:**
  difficulty at most 15, a mean sentence of at most 9.5 words, and more than none and at
  most 3 minutes. Both Easy floors are dropped for placement. The rest of Easy is A2.
- **The floors stay the weekly writer's.** The Easy spec in full, both floors and both
  ceilings and short (`meets_easy`), is still what the weekly is written to and what the
  Easy-spec target row counts. Only placement changes, so the shelf counts the spec apart
  from A1.
- **One rule for every count.** `text_level`, `cefr_rows` and the stage floors read the
  new placement together, as they read the old one.

What it does not overturn: B1, B2 and up and every written level stay as they were, and
"short" still decides A2. Whether the 3-minute rule should is left for its own decision.

### French false friends are practised as the card says them — 2026-11-17

David, 2026-11-17 (ling-fr's draft, approved as written), French's false friends toward
Beta, under "A practice for every hard spot" (2026-10-13).

- **One question: "What does it mean here?"** It is asked of a word the card flags as a
  false friend, in a line the reader finished. The two answers are the list's own: what
  the word means (*currently, at present*), and the English word it looks like
  (*actually*). The rule says both: "Actuellement looks like the English “actually”, but
  means “currently, at present”."
- **Never more than the card says.** A word is asked only where the card would flag it:
  on targum's list, the list switched on, and, for an entry the list gates by part of
  speech or by the word after it (*matériel* the noun, *assister à*), only where every
  use of the word in the text passes. The card gathers those uses over its page; the
  practice gathers them over the whole text, which is never less strict.
- **Only beside English, text by text.** The look-alikes are English words, and the card
  says them only while a text is read into English. So a false friend counts, and is
  asked, only from a text read into English. That is the reader's own language where the
  text has a translation into it, and otherwise the translation the text has, as its card
  chooses (qa on #1295). A reader who has met none that way, and is not reading into
  English, sees the spot with one line saying why in place of how often it was met, and is
  never asked.
- **Off with the card.** `TARGUM_FALSE_FRIENDS=0` takes the spot off the page, including
  the friends already counted into a text's `practice.json` while it was on.
- **Every item is the hard kind**, because the wrong answer is always the one the word is
  taken for. No line is shown where "the other answer is right": the French word never
  means its look-alike.
- **The Russian line is David's pick** (2026-11-17, the second of three candidates): «Ложные
  друзья здесь — французские слова, похожие на английские. Чтобы их тренировать, читайте с
  переводом на английский.» It tells the reader how to be offered the practice.

### Signup opens before payments, and the beta is comped to Plan — 2026-11-15

David, 2026-11-15. Open signup no longer waits for payments (targum-internal#59). On the
day the open-signup switch goes on, plans go on with it, and the people already reading
keep what they had. It amends "Sign in with Google goes live, and signup opens to anyone"
(2026-11-14), "Free and Plan, behind a switch" and "A monthly cap is the second press that
lasts" (both 2026-10-09), each in place.

- **`TARGUM_PLANS=1` from switch day.** Free and Plan are as the 2026-10-09 entry draws
  them.
- **Comped to Plan until 2027-03-04:** every account that exists on switch day, and
  anyone let in from the waitlist while invitations are still going out. *(Amended
  2026-11-18, David: once plans are on, Let in and signup no longer comp; existing comps
  run to 03-04; `targum comp-beta` still comps by hand.)* Paid opens on Monday 2026-11-23,
  with open signup the same day, and anyone let in or signing up from then starts on
  Free: a comp hides whether a reader would pay, and the go/no-go on 2027-02-18 counts
  paying readers.
- **A new sign-up gets Free:** 60 credits a month, a word list of 300 words, and no
  subscriptions to a channel or a podcast.

What it does not overturn: the open door's safety, the box ceiling and `Library.claim` as
the one gate, as the 2026-11-14 entry says. A comp is Plan, so it spends on the same rails.

### Payments are Paddle's, by a hosted checkout — 2026-11-15

David, 2026-11-15. Paddle is the payment provider, as merchant of record, so the provider
the older entries waited for is chosen. It amends "Free and Plan, behind a switch", "The
plans page is the one place money shows", "Your account is the board's sections", "A
refusal is drawn on one of five surfaces" and "Refusals say what to do next" (all
2026-10-09), each in place.

- **Paddle is the merchant of record.** It is the seller on the reader's receipt and
  handles the sales tax, so targum keeps no card and no tax table.
- **The checkout is Paddle's hosted one, reached by a redirect.** A pay press goes to
  targum's own server, which answers with a redirect to the checkout Paddle hands it. The
  reader pays on Paddle's page and Paddle sends them back to targum's.
- **No provider script on targum's own pages.** No Paddle script, frame, overlay, font or
  image is on any page of ours, `/plans` included. The only Paddle script a reader's
  browser runs is the checkout's own, on Paddle's origin, after the reader has left ours.
- **How that squares with "A reader fetches nothing from any other site"** (2026-10-30).
  The rule is about what a page of ours loads, and with this a page of ours still loads
  nothing from Paddle: `script-src`, `style-src`, `font-src`, `img-src`, `frame-src` and
  `connect-src` stay as they are. The checkout is a navigation the reader chose by
  pressing, the same kind of exception as an outbound link, and like Continue with
  Google, whose page holds an anchor to Google and no Google script (2026-11-14). The one
  policy change is the pay press's own page: its `form-action` names Paddle's checkout
  origin and nothing else, because Chrome checks a form's redirect against it, as the
  approval page names a client's callback. Readers, saved copies and every other page
  keep the policy they have.
- **Prices as set.** Plan is $16 a month, with 480 credits a month. There is no
  quarterly or yearly cadence (David, 2026-11-18: "we just want the 1 month plan").
  Top-ups are 60, 180 or 300 credits at $3 an hour: $3, $9 and $15. The $3 top-up stays
  even though Paddle's fixed fee for each sale takes a larger share of it.

What it does not overturn: a cost is still credits everywhere but `/plans` and the
checkout, a build is still quoted and pressed, and `Library.claim` is still the one gate.
The pay buttons stay greyed, with "Payments open soon", until the checkout is live.

### A reader says our estimate until anything in it is marked — 2026-11-15

Design's pick of option A in targum-internal#724 (split from #723 P2 7); David,
2026-11-15. A new reader's first text said "0 of 235 known" and the Home that followed
it said "You know about 44% of the whole recording (our estimate)" for the same text.
Both were true, and to somebody who had just done the words check they read as a
contradiction. It amends "What does not change" in "A text's figure is our estimate
until your marks settle it" (2026-11-04) for the reader's bar and its list line only.

- **Until any word in the text is marked known or learning, here or in another text
  (marks are the language's, not the text's), the reader says Home's figure:** "About
  44% (our estimate)" in the bar, "(our estimate)" quiet beside the number, and "About
  44% (our estimate) · 235 words to mark" on the list. It is the server's own figure for
  the text (`estimate.shown`, through `/readers?name=`, the row Home and the Library
  read), so the two pages print one number. A word ignored is not a mark of knowing and
  does not end it.
- **On a text in parts** the figure is the whole text's, as Home's is, and the count that
  replaces it is the part's.
- **The first mark brings the count back**, "1 of 235 known", which counts marks only as
  before; the reader has just made it. The finish box and every figure about the reader
  still count marks only.
- **Asked only where it can be answered:** served, signed in (or on a machine with a
  key), and online. Signed out, opened from disk and a saved copy offline ask nothing
  new and say the count as before. A text the server does not measure, or estimates at
  none of it, says the count, and a reader with a mark in the text already asks nothing.
- **Home keeps our estimate until the reader's marks settle the text,** so after the first
  mark Home can still say "About 44% (our estimate)" while the reader says "1 of 235
  known". That is a count in its own words, not a second percentage.

### Sign in with Google goes live, and signup opens to anyone — 2026-11-14

David, 2026-11-14. Continue with Google was built for invited readers whose mailed link
died in spam or on the wrong device (targum-internal#304, #276), and it waited on a client.
It goes live now. In the same decision signup opens to anyone, by Google and by the
mailed link together. That reverses the "not yet" of 2026-11-12, which kept the beta
invite-only after #485 shipped behind its switch. This entry amends "A stranger is told
the door is by invitation before they knock" (2026-11-03), "When the door is open, every
door says so" (2026-11-10) and "Your account is the board's sections" (2026-10-09), each
in place.

- **Google proves the address and is not a second identity.** The account is keyed on
  the email address, as #304 built it. Continue with Google opens the account whose
  address Google has verified, and never a second spelling of it. The scope is `openid
  email` and nothing more. Our page holds an anchor to Google and no Google script,
  widget or image (§11). We keep that Google is on for the account and when it was last
  used. We never keep Google's account id, name, picture or tokens.
- **Where it is drawn.** Continue with Google is a quiet outline press over "or" and the
  email form, as #304 drew it, on three doors:
  - /account/signin;
  - the invitation's page (`?invited=1`, "The invitation's link leads with signing in",
    the same day);
  - the front door, under its form, only while signup is open. While the door is shut the
    front door's one field joins the waitlist, and a Google press beside it could only
    be refused, so a shut front door draws no Google.

  It is drawn only where `google.configured()` holds, so a machine without a client shows
  no door that would answer 404. The words are "Continue with Google". Sign in, Sign up and
  the invitation all lead to one account, so one label serves them all.
- **Account lists every way in** (targum-internal#502). In Account, the Email row
  becomes "Ways to sign in", one row per way:
  - **Email link** shows the address, with no press. It is always a way in and cannot be
    removed. Changing the address stays undrawn, because nothing behind it exists.
  - **Google** says "Linked", with the last day it was used and an Unlink press, or "Not
    linked", with a Link press.
  - **Link** goes through Google as sign-in does and returns to Account. It links only
    when Google proves the account's own address. Any other address is refused in one
    line that names the address Google returned and says to choose the account for this
    one. Two addresses would make two accounts, and Link does not open a second one.
  - **Unlink** asks nothing and says "Unlinked · Undo" for a few seconds. After that, a
    Continue with Google for this address does not sign in. It is told "Google sign-in
    is off for this account. Use the email link, or link Google again from Your account."
    beside the email form.
  - **The first Continue with Google links Google**, for an account that has never
    unlinked it. Google proves the address as the mailed link does, so that press
    consents to Google as a way in. An account that unlinked Google is linked again only
    from Account.
  - **The last way in cannot be removed.** Today email is always the last one, so the rule
    never refuses anybody. It holds for any way in added later. The server refuses such a
    removal, and the page does not draw that press.
- **Signup opens to anyone, by both doors at once.** With `TARGUM_OPEN_SIGNUP` on, a
  stranger's verified Google address opens an account as a mailed link does. Each door
  draws its open copy as the 2026-11-10 entry says, with Google added as above. Google and
  the email link are never open one without the other. With the switch off, Google signs
  in only an address that may join, which is the guest list and the invited, and refuses
  any other address with the shut door's line, as #304 built it.
- **The open door has the same safety at both doors.** The throwaway-domain refusal, the
  hour's cap on new accounts and the per-domain count apply to a Google sign-in as they do
  to a pressed link. A new account is free and spends on the free plan through
  `Library.claim`, inside the box ceiling. Opening signup changes no spend rail.
- **The order.** First #477's finish items, then a live test of both doors on the box with
  a Google client and the switch on. The Privacy Notice must name Google as a way to sign
  in, and say what it receives, before the button is drawn on the box. The switch goes on
  only on David's word, after that test. Until then the code and the copy merge with the
  switch off, and every page stays as the 2026-11-03 entry draws it, Google aside.
  *(Amended 2026-11-15: open signup does not wait for payments (targum-internal#59).
  `TARGUM_PLANS` goes on with it, the accounts of switch day and those let in while
  invitations go out are comped to Plan until 2027-03-04, and a new sign-up gets Free;
  see "Signup opens before payments, and the beta is comped to Plan".)*

### Connecting an app again replaces its older grant, and a grant left alone ends — 2026-11-14

David, 2026-11-14 (targum-internal#722), on what builder-3 found and qa-claude confirmed
while finishing Connect (#721, targum#1229): approving an app again left the reader's
older tokens for it alive, a refresh token never expired, and Account showed one grant's
scopes where it should show them all, so a live `chat` scope could drop off the page meant
to revoke it. It amends "A scope is a press that lasts" (2026-09-22), "The grant is one
press, and chatting is included" (2026-09-24) and the What's connected row of "Your
account is the board's sections" (2026-10-09).

- **Approving an app again revokes the reader's older live tokens for that app.** The new
  grant is the one that stands, so connecting again replaces what the app may do, and a
  scope left out of the new request ends with the old grant.
- **A refresh token expires after 90 days idle, and is swept.** A scope is still the one
  press that lasts, but it lasts while the app uses it: an app left alone for 90 days is
  approved again before it reaches the account. Spending stays inside `CHAT_BUDGET` and
  the month, as before.
- **Account shows the union of the scopes on live tokens**, and leaves out an expired
  access token. A scope that still works is never missing from the page that revokes it.
  Disconnect still revokes everything for the app.

What it does not overturn: the grant is one press on targum's own page, the model cannot
press anything, and `record_turn` is still the one tool that spends without a card.

### Send to Anki talks to the Anki on your own computer — 2026-11-14

David, 2026-11-14, approving design's spec on targum-internal#540 with every decision as
recommended, under the LingQ parity that starts before Launch (2026-10-27). At a desk,
Your Words sends the reader's learning words straight into their own Anki through the
AnkiConnect add-on, and a second press sends only what changed. It amends "A word is
said by a person where one recorded it" (2026-10-31) on recordings in a deck, and stands
beside "A reader fetches nothing from any other site" (2026-10-30) and "The Anki deck
carries each word's sound" (2026-10-21), whose export is unchanged.

- **Your Words may call the reader's own AnkiConnect at `http://127.0.0.1:8765`.** That
  page's policy is `connect-src 'self' http://127.0.0.1:8765`, and it is the only one:
  every other page, every reader and every saved copy keeps `connect-src 'self'` exactly.
  It is the first policy to name a host other than `'self'`, and it fetches nothing from
  another site. Nothing is loaded from it; the request goes to an app on the reader's own
  machine; every clip comes from targum's own origin, and the page hands Anki the bytes,
  never an address to fetch.
- **Recordings go into the deck with their credit, where the licence lets them.** A
  line's recording carries the credit its licence asks for in the note's Source. A line
  from a shared-shelf text whose licence does not let it leave is never sent: the word
  takes its first line from a text that may leave, and gets no gap card only where there
  is none. (David, 2026-11-15.)
- **Send never makes new sounds.** It sends the word sounds and line recordings already
  on disk, with no claim and no job. A word with no sound yet goes in silent until Hear,
  or the deck export, makes one.
- **Learning words only.** Stages 1 to 4 are added. A known word already in Anki is
  updated and never added, and an ignored word is never sent. Nothing is deleted from
  Anki, and its scheduling is never touched.
- **The sentence is the first line the word was met in**: the earliest finished text, at
  the line the word first comes round in, so a note does not change between sends.
  Recording the line a word was saved from would be a card of its own.
- **A reader who imported the `.apkg` gets only the Gap card** for the words already
  there, so their own card and its history stay as they were.
- **A phone shows no Send to Anki**, because AnkiConnect is a desktop add-on. It keeps
  Export as an Anki deck and CSV. The notetype, the states and their lines, and the
  tests are the spec on #540.

### A word can be known by ear, and only the reader says so — 2026-11-14

David, 2026-11-14, approving design's spec on targum-internal#536 with D1 to D7 as
recommended, under the LingQ parity that starts before Launch (2026-10-27). A reader can
know a word when they hear it and not when they read it, in Hebrew without points
especially, or the other way round. Your Words and Your Progress count both.

- **Known by ear is one flag beside the stage, yes or no (D1).** It is not a sixth stage
  and has no ladder of its own. The two marks are independent: the ear mark never moves
  the stage, and a stage press never touches the ear mark. Its date is kept from the day
  it ships, and nothing is filled in from before.
- **Only the reader's press writes it.** The press is a toggle, Known by ear («Знаю на
  слух»), on its own line under the five stages wherever a word's card is drawn, and a
  second press takes it back. It is the desk's quiet outlined button, filled with the
  teal wash when pressed, and never leaf, which stays Known's colour. No player,
  dictation, finish, chat tool or connector tool writes it, and no model can press it:
  "A scope is a press that lasts" is not widened.
- **A word known by ear and never marked when reading has no reading stage (D2).** It is
  not on the list, not in the free cap, and is drawn in the text as an unmarked word.
- **Every "% known" stays the reading figure, and no text gets an ear figure (D3).** Ear
  is shown as counts only: on Your Words, on Your Progress, in the exports and in the
  connector.
- **Known keeps its name (D4).** It is not renamed "Known when reading"; the ear mark is
  the one qualified.
- **No bulk press in v1 (D5).** Every ear mark is one word and one press, measured for a
  few weeks first.
- **Dictation's result opens a word's card on a tap (D6)**, toggle included. This amends
  "Sentences: dictation and fill the gap" (2026-10-27), where neither practice offered
  the control. The result still writes nothing and scores nothing, and fill the gap is
  unchanged.
- **Anki gets a tag, `targum::ear`, not a listening card type (D7).**
- **How to make a first mark is said on Your Words (David, 2026-11-18).** "Know a word
  when you hear it but not when you read it? Open the word and press Known by ear." is a
  quiet note under the list's head while no word is known by ear, and gone after the
  first. Your Progress keeps only the "{n} known by ear" figure under words known; the
  start line under its totals is gone, and so is the note under the ledger explaining
  "learned on targum", whose label stands on its own.

### A daily goal counts days, never a run — 2026-11-14

David, 2026-11-14, approving design's spec on targum-internal#537 with its four
decisions as recommended, under the LingQ parity that starts before Launch (2026-10-27).
§1 makes goals a ledger, and "The streak is the longest one, and the current one is
refused" (2026-09-03) stands: a goal is a threshold the reader chooses, laid over Days
active ("How you got here", 2026-10-30), and never a streak.

- **A goal is a lens on the record, read again when it changes (1).** Met or not is
  worked out on the page from the totals it already has, against the goal as it is now.
  There is no goal history and no "goal met" row, so there is nothing to break.
- **Counted out of the period's 7 or 30 days, never as a run.** "Daily goal · 18 of 30"
  stands under "Days active · 21 of 30", on Week and Month only. Nothing counts days in a
  row or the gap since the last day met, and today is not judged: its square is drawn as
  any day under the goal until the goal is reached. A day active but under the goal
  keeps a lighter tint, a day with nothing is quiet, and "missed" is never said.
- **Practice does not count toward a day (2).** Nothing records it, and Sentences records
  nothing on purpose. If practice should count, it belongs to Days active as a whole, on
  a card of its own.
- **One line at the foot of a finished section, the day the goal is first met (3)**, once
  that day, in the ledger's increment, as the longest run is delivered. Nothing on a day
  it is not met. Otherwise the goal lives on Your Progress only: no reminder, no mail, no
  notification, nothing in the chat or the connector.
- **Words read or minutes listening, from fixed steps (4):** 100, 250, 500, 1,000 or
  2,500 words; 5, 10, 15, 30 or 60 minutes, which are minutes watching for Aramaic and
  Yiddish. Reading time is not recorded, so a minutes goal is listening and watching, and
  its label says so. One goal per language, off by default, set from a quiet link on Your
  Progress, and never asked for by the arrival or Home.

### Meanings in the language itself, bought a tap at a time — 2026-11-14

David, 2026-11-14, approving design's spec on targum-internal#538 with its five decisions
as recommended, under the LingQ parity that starts before Launch (2026-10-27). It amends
"A reader's chrome is the reader's language" (2026-11-03): "the meanings stay the text's,
and nothing is bought" still holds for every reader who has not made this one choice.

- **Opt-in, per language.** "Meanings of Hebrew words", In English | In Hebrew, is a row
  of Your languages for each learned language that has meanings (Hebrew, French, Russian
  and Italian). It is off by default, never offered by the arrival, and has **no level
  gate (5)**: its note says who it is for, "For when you can read a definition in
  Hebrew".
- **Bought per tap, through `/gloss` only (1).** With it on, a card opened on a word whose
  meaning in the language is not held buys that one word, with its sentence, on
  targum's account, by the tap path that already buys a translation meaning. Never by a
  build, a rebuild or a pass over the catalogue, and **no backfill (4)**: the cache fills
  with the words readers meet. A backfill would be quoted on the card first.
- **The translation meaning is shown under it (2)**, quieter, as "In English: …". It is
  free and already on the page, and it is the check on a model-made definition that is
  wrong or harder than the word.
- **Hebrew definitions are unpointed to start (3).** Whoever chooses this reads unpointed
  Hebrew, and nikkud is the least sure part of a model's Hebrew. ling-he reads a hundred
  answers before the row is offered, and may reverse this after.
- Your Words and the practice card show the meaning in the language where it is held,
  and never buy. The translation beside each line, the chrome and the chat are
  unchanged.

**Hebrew is offered — 2026-11-19.** David, on ling-he's second read and her three fixes
(targum-internal#538). A definition never writes its word, with a prefix or an ending
(עצם, never «עצמו»), nor a word of its family where a plain word says it. A meaning is
the word's sense and nothing more: no note on its grammar or its sentence. An inflected
form (קחו) is defined as its dictionary form (לקחת), or left empty. A meaning that cannot
be given is kept as asked and empty, so it is never bought twice, and the card keeps the
English. The row is offered on every install, and off for every reader until they choose
it. French, Russian and Italian wait for their own reads.

### An offline copy follows its text when opened online, and Remove can be undone — 2026-11-14

David, 2026-11-14, on design's finish pass of Saved (targum-internal#720, P1 4 and P2 9).
It amends "A served reader loads its files once" (2026-10-29), which left a saved text as
it was saved until it was saved again, and so reconciles it with "A worker keeps what the
reader saved, and fetches nothing else" (2026-10-09): a saved page that opens online is
saved again as it is now. It also amends "What is saved is a page of the account's"
(2026-10-09) on removing.

- **An offline copy is refreshed when its text is opened online.** A corrected line, a
  re-cut or a new recording reaches the copy on the next open with a connection, so
  "Saved on this device" stays true. The copy is still whole, the page as it stands on
  disk, as a save asks for it. It is fetched for the page that is open, so nothing is
  fetched in the background.
- **Remove and Remove all say "Removed · Undo" for a few seconds, and ask nothing
  first.** Offline, a copy can be the only one there is, so the press can be taken back.
  There is no confirm.

### The invitation's link leads with signing in — 2026-11-14

David, 2026-11-14, on design's finish pass of the first run (targum-internal#723, P2 3):
an invited reader pressed Sign in in the letter and was met first by "New here? Join the
waitlist". It amends "A stranger is told the door is by invitation before they knock"
(2026-11-03) for the one visitor who already has a door.

- **The invitation's link carries `?invited=1`**, beside `?lang=ru` where the letter adds
  it. With it, the sign-in page leads with signing in and does not show the waitlist
  line. Without it, the page is as the 2026-11-03 entry says, or with the door open as
  "When the door is open, every door says so" (2026-11-10) says.

### A signed-in reader's /connect says what is connected — 2026-11-14

David, 2026-11-14, on design's finish pass of Connect (targum-internal#721, P2 7): a reader
with Claude connected still met "Connect in two minutes" as if new. It amends "The
connector's pages are the boards'" (2026-10-09), which drew /connect the same for
everyone.

- **Signed in, /connect says which apps are connected, linking to Account** (Your
  account's What's connected, `/you#connections`), where an app is disconnected. A reader
  with nothing connected, and a stranger, see the page as before.

### A filter names what it shows, and Upload is not the card's press — 2026-11-13

David, 2026-11-13, on Home's one card with a podcast picked and Listen chosen in the
filter: "you can't tell what button to press to listen, there are two listens", and
"user might accidentally hit upload". The row read Listen · Something else · Listen ▾, the
two Listens in the same tonal pill, and under the hairline the filled Upload was the
heaviest thing on the card. This amends "Home's one card finds what fits you"
(2026-11-01), which made Upload "the page's one filled press", and "Home's one card offers
the words to learn first" (2026-11-05), which named the media Read, Watch and Listen.

- **The filter says the kinds it shows: Texts · Videos · Audio.** A verb belongs to the
  press that does it (§6, "a control names what the person will do"), and a filter is not
  doing anything; so the media are nouns, and the press names them ("Audio", "Videos ·
  5–15 min"). No two controls on the card say the same word.
- **The filter stands at the end of the row**, apart from the pick's verb and Something
  else, so it reads as what the card shows rather than one more thing to do.
- **The pick's verb is the card's one filled press** (§9; §12, "The desk's controls are
  one layer"): Read, Watch or Listen.
- **Upload is the reader's own, not the suggestion's.** It stays under the hairline,
  further down, as a quiet line press (`.btn.ghost.outline`) that says "Upload your own",
  with a thumb's 44px. A press by mistake only opens the Upload page, where nothing is
  made or spent until the reader confirms. Upload also stands in the bar on every page,
  so if the card's copy still pulls the eye the next step is to take it off the card;
  that is David's call, not this entry's.

### In the text on its own, a line's play opens its translation — 2026-11-13

From the LingQ comparison of 2026-10-27, which David started before Launch (targum-internal#539). LingQ's sentence mode is one sentence heard and translated in one press. In Beside and Under, a line's ▶ already did that, and in the text on its own the translation was a whole-page switch away.

- **The press is the line's own ▶.** In the text on its own it plays the line and opens that line's translation under it, drawn as Under draws one. One line is told at a time. It stays after the voice so it can be read, and goes on the next line, Esc, or a change of view. Beside and Under are unchanged. No new control, no second player.
- **Hear first holds the translation back with the line** and gives both back when it ends.
- **Step line by line steps lines.** ⋯'s ‹ › went a word or five seconds while the row said "line by line". They now go to the line before or after and play it. The strip keeps its word step. `h` hears the line you're on. ↑ ↓ stay the film's, because in the long scroll they scroll.
- **It plays only audio the page has, so it spends nothing.** A silent section's audio still comes from Hear this section, the reader's own press, with its cost said, on `Library.claim_turn` (kind `voice`). A ▶ that voices one silent line is not offered. Voicing a sentence is a spend no existing path makes (a word is a gift up to four words, and a section is a priced press), and it waits for David (#539).

### Topics in What next are weighed by how common a word is — 2026-11-11

targum-internal#608 fills the Topics slot "What next leads with your biggest grammar gap"
(2026-10-30) kept empty, with the share David approved on 2026-10-30 (weighted, as the
topic-tagging plan recommends) and the lexicon he kept live on 2026-11-10 (#606).

- **A bar a topic, under Grammar.** One row per topic in the lexicon's `shown` list, in
  the list's fixed order so a bar never moves as the numbers do: the topic's name, a track
  filled with leaf to the share, and the exact percentage. The track is in the grid's
  36rem. The weakest bar is outlined in teal, as the grid's weakest row is; with one bar
  there is nothing to set it against, so no outline, as with the grid.
- **What a bar measures.** Of the topic's lemmas inside the yardsticks' top 20,000, the
  share the reader has marked known, each weighed by log(1 + its blended rate per million)
  over news, conversation and literature, read off the snapshots "How much Hebrew you
  understand" reads; Religion & tradition falls back to the Bible's. A word in two topics
  counts in both. `general` has no bar.
- **Both floors.** A topic is drawn only when it is shown and has 60 lemmas in the top
  20,000. Under 100 known words (the ledger's figure) there are no bars, only "Once you
  know 100 words, we'll show how much of each topic you know. Mark the words you know as
  you read." Never a row of bars at 0%.
- **A bar opens its words to learn next.** Each bar is a button: it opens, under the
  list, the topic's eight commonest words not on the reader's list at all, each with the
  meaning the glossary already holds (a verb's under its verb entry) or none. Nothing is
  bought for it. A topic is named as Find names it (`find.topic.*`), one name a topic.
- **Where there is no lexicon nothing is drawn**, as on a laptop or CI checkout without
  `topics.json`, and the slot stays hidden. Hebrew only. Where there is no grid, Topics
  stands alone under the two lists and "Grammar" is not said over nothing.

### When the door is open, every door says so — 2026-11-10

Amends "A stranger is told the door is by invitation before they knock" (2026-11-03,
below), written while the beta was invitation-only and #485 waited. #485 shipped on
2026-11-10 behind `TARGUM_OPEN_SIGNUP`, off by default, and changed no copy, so with the
switch on every door still asked a stranger to join a waitlist that no longer stands
between them and an account (design's finish bar, targum-internal#477; #671). The test is
`signup_is_open()`, the switch asked for with plans on, and every template that draws the
waitlist asks it.

- **The call to action is "Sign up", to /account/signin.** The bar, the foot, a text's
  public page, /connect and the closing section of the front page and /aliyah say it where
  they said "Join the waitlist". Where a page has the form, its one field sends the
  sign-in link, as /account/signin's does. The closing section is "Sign up", then "Start
  learning Hebrew this way." and "Enter your email and we'll send you a link. There's no
  password." Every "We're opening in small groups" goes.
- **Sign in drops "New here? Join the waitlist"** and the invited clause: "We'll email you
  a link, so there's no password. If you're new, the same link sets up your account."
- **The try box keeps the link for them.** "Sign up and this link will be waiting for
  you." Once in, Upload opens with it in the box, and it is got ready on their own press
  like any link they paste, through `Library.claim`. Let in's gift build (2026-10-01) has
  the operator's press behind it; the open door has none, so it builds nothing.
- **The FAQ's "When does it open?" goes.** /connect's "Do I need an account?" ends at
  "that's what your AI reads.", and its account line is "You'll need a targum account."
  with Sign up.
- **"Free to read once you're in." stays** beside a text page's Sign up. "Already invited?
  Sign in to read it" goes, since Sign up and Sign in are one page. "Free to start, with
  the whole library open." and the front page's "Once you're in" note stay.
- **A signed-out reader keeps "Sign in to keep the words you mark"** and loses "New here?
  Join the waitlist" beside it: the sign-in page tells a new reader what the link does.
- **The door's only new lines are its refusals:** "We don't open accounts at throwaway
  addresses. Use an address you keep." and "We can't open more new accounts this hour.
  Try again in an hour." An inbox taken off the guest list is told "We can't open an
  account at that address." rather than "targum isn't open yet", which an open door
  never says.
- **With the switch off, every page is as the 2026-11-03 entry says**, byte for byte, and
  so it is with the switch asked for and plans off. A render test pins both. The Russian
  is ling-ru's, for David's read.
- *(Amended 2026-11-14: David decided to open signup, and Google opens with the mailed
  link. With the switch on, /account/signin, the invitation's page and the front door's
  form also draw Continue with Google. The front door draws it only while open. See "Sign
  in with Google goes live, and signup opens to anyone".)*

### Russian says every credit amount in points, and minutes only for a duration — 2026-11-09

Supersedes the split in "Russian says a cost in minutes and a balance in points"
(2026-11-03, below). ling-ru found the subscriptions page saying one cap in two units —
«Лимит — 60 мин в месяц» beside «Осталось 12 баллов» — and David decided on 2026-11-09:

- **An amount of credits is points, everywhere.** A cost, a set's total, an estimate, a
  monthly cap, what is used and what is left: «Займёт 12 баллов», «Всего займёт 3 балла»,
  «около 8 баллов на новое», «Баллов потрачено в этом месяце: 5 из 60», «Лимит баллов в
  месяц: 60». The confirm page's exception is no longer one, because it is the rule.
- **«мин» says a duration only.** How long a video, a recording or a read is, how long a
  build will take: «12 мин видео», «Будет готово примерно через 7 минут». The rate line
  still joins the two: «Один балл — это минута аудио или видео».
- **Every count takes its form,** 1 балл, 2 балла, 5 баллов, 21 балл, and «около»
  takes the genitive: около 1 балла, около 5 баллов. A number that has no plural key of
  its own goes after a colon or in brackets («Лимит баллов в месяц: 60», «лимит баллов
  на «…» (60) исчерпан») so it cannot take the wrong form. English still says credits.

### The box's line is measured, not cut — 2026-11-09

David, 2026-11-09 (targum-internal#472), answering the §14 re-audit of the chat drawer,
which asked whether the fallback merged on 2026-10-28 (targum#966) belongs here. It
amends "Talk is a sheet over a dimmed page" (2026-10-09), which gave a reader's box one
line.

- **In a reader the box has two lines, and the field's width picks.** "Ask about it or
  write in {language}" («Вопрос о тексте {language:adv}») where it fits on one line,
  "Ask about it" («Спросите…») where it does not.
- **Not an ellipsis**, because a textarea's placeholder takes none in Chromium, whatever
  chat.css asks: the old line was cut mid-letter, "Ask about the text, or wri", on a
  390px phone.
- **Measured, not set by a breakpoint.** `placeholder()` in chat.js measures each line
  in the field's own font against its width less padding, takes the first that fits or
  else the last, and measures again when the field's width changes, so a phone turned on
  its side gets the long line back. At a desk the field is about 235px and shows the long
  line; a phone's sheet leaves about 158px at 390 and 88px at 320, and shows the short.
- **Only a reader's box has a second line.** "{language} or English" and "The word, and
  the sentence it was in" pass through the same chooser with one line each.

Pinned by `test_in_a_reader_the_box_s_line_fits_the_drawer` and
`test_the_long_line_fits_for_every_language_read`.

### Russian grammar on Your Progress: Aspect | Cases, and More — 2026-11-09

David, 2026-11-09, passing design's v3 mock of targum-internal#639 ("looks good"), after
choosing all six of ling-ru's additions on 2026-11-06. It extends "What next leads with
your biggest grammar gap" (2026-10-30), "The Mishkal list beside the Grammar grid"
(2026-11-02) and "What next is quick to take in" (2026-11-03), which were Hebrew's only,
to Russian. Hebrew's What next is unchanged.

- **The tabs are Aspect | Cases**, under "Grammar", where Hebrew has Binyanim |
  Mishkalim, with the headline's gap above them and its tab open on every load. With one
  grid only there are no tabs, and with neither the two lists stand alone.
- **The Aspect tab** is aspect × tense on Hebrew's five columns. The perfective present
  is a hatched square spoken "No such form", drawn whatever the counts, never "—". The
  future is read from буд- (the tagger stores будет as present), and a perfective stored
  as present is its future. Participles and gerunds leave Past and Present for More.
  Under the grid, **aspect pairs** from ling-ru's reviewed list, once both halves are
  met: one known first, then neither, then both, four rows and a line counting all.
- **The Cases tab** is case × number, with its own row **"Accusative, animate", which
  counts nouns only**: no head is stored, so an adjective agreeing with an animate noun
  is in neither accusative row. Under the grid, **where and where to** (в, на, за, под by
  где? and куда?), read by the first cased word within three after the preposition.
  **Where and where to is never named the biggest gap**: it is adjacency, not a parse.
  Only an aspect row or a case row can be.
- **More is a fold**, a `<details>` under both tabs, shut on every load, rather than a
  third tab that would never be the gap's and so never open. In a course's order:
  **verbs of motion** as **two pooled squares**, one way and there and back, because a
  square a pair could only ever be 0% or 100%, then a list of each pair met, known or
  not; **nouns in -ь**, feminine and masculine; **participles and gerunds** by aspect,
  noted as taught at B1. Voice is not stored, so a participle is sorted by its suffix and
  one the rule cannot sort is left out, as a biaspectual verb, a vocative and a neuter -ь
  noun are.
- **Every square with a figure opens the forms met**, each with its dictionary form, its
  meaning and "known" or how often it was met, **one list open at a time** across the
  tabs and More. **Meanings are in the reader's meaning language** (English for most),
  the reader's own first, then the glossary's where it already holds one; nothing is
  bought for it.
- A row names itself in the page's language, and in English with the Russian term under
  it. Same floors (10 a square, 30 a row), fill, outline and tap as Hebrew. Nothing here
  feeds the level, the ledger or a headline count. The Russian lines are ling-ru's first
  pass, for David's read.

### Progress leads with what you can read — 2026-11-08

David, 2026-11-08 (targum-internal#659), choosing version E of the lemma-disclosure mock
after ling-it's audit of the level ladders. For French, Russian and Italian the card
"Texts by level" and its "{n} words to go" rows give way to **"What you can read in our
library"**. Hebrew keeps its card, and Words you knew stays as it is.

- **Coverage leads.** Three rows count the language's library texts by the share of their
  running words the reader knows, the Library's own figure for a text (`_known_of`, so a
  built copy's measure and our estimate where those are what the Library prints): **Ready
  for you: you know 98% of their words** (98% and up), **A stretch: 95 to 98%**, and
  **Not yet: under 95%**. Each row starts with the exact count of texts. 98% is Hu and
  Nation (2000); 95% is the minimal threshold in Laufer and Ravenhorst-Kalovski (2010), and
  not a cliff (Schmitt, Jiang and Grabe, 2011). A text with no measure is on no row. These
  are the card's own cut-offs: the Library's bands stay 90% and 80% ("The Library's bands
  count running words", 2026-11-01).
- **The ready row opens Read it now** (`#see/now`). No shelf filter stops at 98%, and Read
  it now holds every ready text, so the row opens the shelf at the reader's level rather
  than a new filter. With no ready texts it is plain text, not a link.
- **The level is said once, with "about", on the Reading level card** (the coordinator's
  call the same evening, for David's review of the PR): the card reads **"About A2"**, and
  its words line **"310 more dictionary words to B1"**. Under the new card's heading, one
  line says what that level counts: "Counted in dictionary words, among Italian's 5,000
  most common." The rung is the measured one, as everywhere, and the count is the one the
  counter makes since targum#1141: known lemmas among the language's `COMMON_TOP`
  commonest. "Lemma" stays off the page. The card's "Show texts you can read now" stays.
  Hebrew's card is unchanged. For these three languages this amends "Your level, v3"
  (2026-10-29), where a European level led as itself and the gap read "{n} words to".
- **The press is Home's find.** "Want something else? We'll look across the web for a
  video, article or podcast at your level." and "Find something to read", which opens
  Home's one card (`/#read-card`). Its search is targum's spend, not the reader's ("Home's
  one card finds what fits you", 2026-11-01), so no credits note stands beside it. It is
  tonal, because the Reading level card already holds the view's one filled press, and it
  is drawn only where `TARGUM_FIND_BUTTON` is on, since without it there is no find to open.
- **How we measure is a fold, closed at first**, a press as Home's How we choose is: what
  comprehensible input (i+1) is, that readers understand a text well at about 98% of its
  words and many still follow it at 95% with more effort, that we count only the most
  common words because they make up most of any page, and that the level is a rough
  guide, so we say "about". Under them a "Research:" line links the four papers, each with
  what it shows: Hu and Nation, 2000; Laufer and Ravenhorst-Kalovski, 2010; Schmitt, Jiang
  and Grabe, 2011; Milton, 2010. They are the desk's first outbound links to research, and
  `test_render.py` pins them as it pins every other outbound address.

What it keeps: every figure is a real count (§6), nothing on the card spends, and the
percentages are facts about texts and this reader's list, as "How much of a text you know
is an exact percentage" (2026-10-29) allows. `test_progress_can_read_browser.py` pins it.

### Scenes bring their words back — 2026-11-07

David, 2026-11-07 (targum-internal#656). A beginner on Home's one card reads the next
scene and little else, so what the scenes themselves bring back is what they keep.
Measured that day on Hebrew scenes 1–100: 43% of dictionary forms are seen once, 11% ten
times or more, 55% in one scene only, and 80% of the forms a scene introduces do not come
back twice in the ten scenes after it. Rosetta Stone, measured the same way in Language
Jones's 2026 review, has 3–5% seen once; textbooks have 25–33%.

- **The bar, per series:** at most 15% of forms seen once, and every form a scene
  introduces comes back in at least 2 of the next 10 scenes. `scripts/scene_recycling.py`
  measures it for free from what the builds already wrote.
- **A new scene is written against it.** Before writing, run the report and give the
  author the owed and pending forms from the last ten scenes; the scene uses at least five
  of them where a person would say them, never at the cost of a line nobody would say.
  `--strict` passes before it ships.
- **Existing scenes are not rewritten by this entry.** Rewriting means re-checking and
  re-voicing; David decides it from the report's numbers for 1–240 and Russian.

### Marking the rest can stay on the lesson — 2026-11-07

David, 2026-11-07 (targum-internal#657), reading a course book in a playlist: "an
option at the end of a lesson to mark all words as known but NOT go to the next lesson."
This adds a third press to "Done marks nothing; knowing them all is a choice"
(2026-10-13) and changes nothing it says about the other two.

- **In a playlist only, and only where the press moves on to the next text.** Under Next
  and "Next, and mark 12 words known": "Mark 12 words known", "Mark 1 word known" for
  one, as a text link, the quietest of the three. A text on its own keeps its Done pair,
  and the last item has none, since its Finish already stays to show the end card.
  With no words left it is not shown, as "and mark" is not.
- **It does what "Next, and mark" does, by the same path, and stays.** The words left
  are marked known in one batch and the item is finished: it is on Your Progress and
  the playlist counts it. The words turn known where they stand.
- **The ink block says so, with its Undo**: "Finished · #4", then "12 words marked
  known", and its three figures. Undo takes back the marks and the finish together, as
  the ink block's Undo always has. Next stays, and pressed later it moves on from a
  finished item and marks nothing more, so the next page has nothing to say.
- **No key.** Neither of the other foot presses has a letter, so this one has none
  either: it is reached by Tab, and once pressed the focus moves to Next.
- The id says what it does: `#done-stay` finishes, marks and stays.

### A course's playlist holds the whole course — 2026-11-07

David, 2026-11-07 (targum-internal#652): one book, one playlist. A course book (the one that
asked has 105 lessons) is read in its own order from the first lesson to the last. Cut into playlists of twenty, the reader has to find where lesson 21 went.

A playlist whose every text is a lesson of one and the same course, built from the same
book, may hold the whole course, up to 200 texts (`MOST_IN_COURSE`). Every other set keeps
the twenty that "A playlist is swiped, and one press takes the set" (2026-09-23) gave it:
a playlist that mixes a course with anything else, holds two courses, or holds a text
still being made is a playlist like any other. A text that is not a lesson of that
course, added past the twentieth, is refused with the usual words. One rule decides it
(`accounts.playlist_most`), and the page, the chat and the connector, and targum's own
sets all ask it. The page's "Up to 20 texts" is not said on a course's playlist.

The set's one press is unchanged and still claims only what is waiting. A course lesson
is never waiting, because `course:` is private and no request can name it ("A book import
is always private", 2026-11-06), so a course's playlist past twenty holds only texts
already made and its press has nothing to spend on. Voicing a lesson is still its own
quote and its own press.

### A course lesson is numbered as the book numbers it — 2026-11-06

David, 2026-11-06 (targum-internal#652, targum#1121): approved as proposed. A reader
moves between the lesson and its translation by the book's own line numbers, so those
numbers are the refs and the margin.

A lesson of a bilingual course book (Assimil, Colloquial, Teach Yourself) is one reader.
It is a heading plus the lesson's numbered lines, each a verse with the ref
`L<lesson>:<line>`, and the margin shows the book's line number. The book's facing
translation is paired to it by those numbers (`course/` is a declared pairing beside
`sefaria/` and `published/`) and is never bought. The book's note markers leave the text,
and each note stands on the translation's line it is keyed to, as a translator's
footnote. A revision lesson is a reader too, with its sections as notes on its heading.
The pronunciation respelling and the exercises are not part of the reader; the exercises
wait for practice cards.

### A book import is always private — 2026-11-06

David, 2026-11-06 (targum-internal#652, targum#1121): approved as proposed. A scanned
book is someone else's copyright in a reader's hands, so nothing built from it may leave
that reader.

A course book, or any scanned book a reader brings, is in copyright unless shown
otherwise. Its extract and the readers built from it are that reader's own. They are held
only in the reader's home, never on the shelf, never proposed to the catalogue, never in
the corpus and never trained on (#161). They enter the private language tables only as
the aggregate counts every import does (2026-11-01). No link, chat or request can name a
course (`fetch.PRIVATE`). The only way in is a file the reader uploaded. Reusing the work
for a second reader who brings the same file is a separate decision, with its own entry
and a check against the privacy notice.

### A source is private unless its kind is listed public — 2026-11-06

David, 2026-11-06 (targum-internal#653, targum#1122): approved as proposed. A private
import whose author forgets to list it would leak into the corpus and the pools
irreversibly, whereas a public source left off the list costs only counts and is easy to
fix.

When the code meets a source kind it doesn't recognise, it treats it as private. One list
in `kinds.py` names the kinds that are public by what they are: the shelf's fetchers,
links, the parasha and the daily (`sefaria:`), the weekly, the dialogues, the curated
videos, and for a file the ingesters that read an upload. A listed kind is still private
in a reader's home, and its licence still decides what may leave. A text of any other
kind is withheld everywhere: never in the corpus ledger, the tables, the imports pool, an
export or the shelf. The back office counts it as "withheld: unknown kind", with the
kinds named, so a missing listing shows up. A source that names a scheme must also have
been read by an ingester the code has, so a new fetcher that reads links is withheld until
it is listed, even though `https` is public by kind for every listed ingester. For a file
with no scheme, the ingester alone decides.

### The night's search leans toward the topics readers ask for — 2026-11-05

David, 2026-11-05 (targum-internal#622, in chat): count the Filter presses with no reader
stored, and spend more of the nightly queries on topics that are thin. This amends "The
open web is searched each night, on the forty topics" (2026-11-03). Behind
`TARGUM_CHIP_COUNTS` until it is switched on, because the privacy notice names no such
count yet: the sentence for it waits on David.

- **A press is a tally, not a record.** Each Filter press on Home's one card adds one to
  its cell: the month, the language, the medium chosen, the topic chosen and the rung the
  reader was at. Nothing else is kept: no reader, no account, no day and no text. A retry
  is not a second press. The count is never shown to a reader.
- **The same dollar, spent where it is missing.** Before the night's searches, each
  topic is weighed by the presses for something to read on it (Read, or no medium
  chosen), this month and the last, at each rung where the pool holds fewer than twelve
  finds on it for a reader at that rung, over one more than what it holds. Up to ten
  topics that weigh most are searched first. The rest keep the rotation, so every topic
  still comes round, and the rotation moves only for the topics it reached in its turn.
  The night's dollar and the month's pacing are unchanged.

### Hebrew Wikipedia and Wikivoyage come back through their own API — 2026-11-05

David, 2026-11-05 (targum-internal#622, in chat): bring the MediaWiki API back as an
open-web source. This reverses the line in "The open web is searched each night, on the
forty topics" (2026-11-03) that said the nightly search "replaces the card's Brave Search
and MediaWiki plan": the search still replaces Brave, and MediaWiki runs beside it. It
changes no rail. Behind `TARGUM_FINDS_WIKI` until it is switched on.

- **The same forty phrases, free.** Each night he.wikipedia.org is searched with the
  chips' own Hebrew phrases, starting where the last night stopped, through the
  MediaWiki API (`list=search`, `prop=extracts`). he.wikivoyage.org is searched only on the
  chips a travel guide answers: travel, food, nature, history, Israel and the holidays. No
  key and no cost. Each request names targum and its contact address in the User-Agent, as
  Wikimedia asks, and waits a second and a half after the last one.
- **The night's caps hold.** At most five pages from each wiki a night, counted with
  whatever the night's search reads there. A page is read only where robots.txt allows its
  `/wiki/` address. The words come from the API, the channel Wikimedia offers for
  programs, and not from the page. Disambiguation pages are skipped. The host and word
  screens, "too short", "one article pooled once" and the sixty days are the night's own.
  There is no adult-or-graphic model check (David, 2026-11-05: the screens are enough).
- **The licence is the site's, said in full.** Every row carries CC BY-SA 4.0, the deed's
  address, the page's own address, and "Wikipedia contributors" or "Wikivoyage
  contributors" as who to credit. A copy that joins the library says "Vowel points and
  notes added by targum", as "A text whose licence asks says we changed it" (2026-11-03)
  has it.

### Home's one card offers the words to learn first, and a pick moves easier or harder — 2026-11-05

David, approving the mocks of 2026-11-05 (targum-internal#614, #615). This amends "Home's
one card finds what fits you" (2026-11-01) and "Show me something harder" (2026-11-02).
Still behind `TARGUM_FIND_BUTTON`.

1. A pick under 93% with at least three unknown words that come up three or more times
   in it carries "Words to know first n": up to five, most often first, no names, each
   opening the word's card as Your Words does. Marking is the reader's act, and nothing
   is marked by showing them.
2. Every pick carries Easier and Harder on its share line, walking to the next pick above
   or below its share within the topic and filters chosen, and Harder walks on under the
   floor. That replaces "Nowhere else: not under a pick" in "Show me something harder".
3. Topic becomes Filter: Read, Watch and Listen, How long, and the forty topics, in one
   field, the press naming what is chosen.

A Harder or Easier press is a suggestion set aside under clause 3.6 as it stands, so the
record needs no new clause. It feeds the learned aim ("The aim moves with what you
finish", 2026-11-05) exactly as Something else does, as a set-aside and nothing more; a
pick Harder walks to under the floor carries `harder` and counts for no aim.

### A borrowed word is easier than its frequency says — 2026-11-05

David, 2026-11-05 (targum-internal#613): the estimate's difficulty gets part of speech, a
loanword flag and the root family's known share, each kept only if it beats frequency
alone on `scripts/eval_estimate.py`'s held-out marks. One did. It amends "The chooser
estimates the words you have not marked" (2026-11-01, below), whose difficulty was
frequency alone.

- **A Hebrew word targum's root lexicon marks borrowed** (טלפון, אינטרנט, קפה; the
  `borrowed` field the lexicon already has, which `deploy.sh` puts on the box) is
  estimated as if it were about five times commoner: its difficulty is the log of its
  place less 1.6.
  Every reader language alike, since the measured readers read in English and an
  internationalism is one in Russian too. A machine without the lexicon estimates as
  before. Nothing new is stored and nothing is spent.
- **A Russian word the Russian root lexicon marks borrowed** (телефон, интернет, кофе;
  `roots-ru`'s `borrowed` field) takes the same 1.6, without a fit of its own
  (targum-internal#633, 2026-11-11). Russian marks are too few to fit one: one reader,
  125 marked words, 9 not known.
- **Measured** (`scripts/eval_difficulty_features.py`, five folds of the laptop's 3,388
  marked words, 289 not known): pooled AUC 0.915 → 0.918, Brier 0.0566 → 0.0560, log
  loss 0.1865 → 0.1848, calibration error 0.027 unchanged. With the weight fitted on the
  other readers only, AUC 0.917; the paired bootstrap's 95% interval is above nought in
  both.
- **Left out, measured the same way.** Part of speech, nouns against verbs, adjectives,
  adverbs and the closed classes: AUC 0.914, and 0.909 with the weights from the other
  readers. (With names and words no built text has given their own weight it reads
  0.923, but that weight measures where a mark came from, not the word.) A loanword list
  drawn from the glosses, a word whose English gloss its consonants spell (579 lemmas,
  private, under `~/.targum/research/loanwords/`): 0.916, inside the noise. The share of
  the word's root family the reader has marked known: 0.916, its weight the wrong way
  round. None needs spend; each can be tried again when there are more readers' marks.
- **The simulated half cannot judge it.** Its truth is built on the estimate's own
  difficulty, so it moves with the change: coverage error 4.0–5.3 points against
  4.0–4.8, within the run's noise.

### Fast speech asks a little more of a reader below gimel — 2026-11-05

targum-internal#614 (David, 2026-11-05, in chat): the research's §3.5, "above about 110
Hebrew words a minute, raise the effective difficulty for readers below gimel". It amends
"What to read next teaches words that come back" (2026-11-01), whose medium bands took
no account of how fast a recording is spoken.

- **How much.** For a Hebrew reader whose estimate stands below gimel (fewer than 4,500
  lemmas, `estimate.Estimate.words`), an item heard at more than 110 words a minute has
  `min(0.03, (wpm − 110) / 2000)` taken off its share before the chooser places it: half
  a point for every 10 words a minute over 110, three points at most. So at 130 words a
  minute a text-and-video item needs 91% where it needed 90%, at 150 it needs 92%, and at
  170 and above 93%. The aim moves with the floor, so a fast item also sorts later inside
  the band. Audio heard with no text on screen goes from 95% up to 98% the same way.
- **Audio and video both.** David chose both: a captioned video is heard at the same
  speed as a podcast.
- **Why this form.** Measured on the finds and the shelf (builder, 2026-11-05): the
  median podcast find is spoken at 120 words a minute and the median YouTube find at 115,
  so 110 touches most native speech, which is what §3.5 intends. A fixed step at 110 is a
  cliff: a podcast at 109 passes and one at 111 is held to 95%. A point per 10 words makes
  a captioned clip as strict as audio alone. Half a point is graded and stays inside the
  gap the medium bands already hold. The research gives a direction and no amount, so
  the 0.5 is a starting point, to be calibrated from what readers finish.
- **Where the rate comes from.** A podcast find's words a minute heard (`pool.Find.rate`:
  its transcript, or two minutes from the middle). A YouTube find's is its track's words
  over its length, counted as `screen.words_per_minute` counts them, from the night it is
  found. Finds kept before then carry none until they expire. An item with no rate takes
  no penalty: every text, every recording on the shelf (all spoken under 110), and the
  shelf's videos, which carry no rate at choosing time.
- **Who it reaches.** Nobody at gimel or above, nobody reading a text, and no language
  but Hebrew, since the threshold was measured on Hebrew. On the day it shipped no reader
  below gimel had a fast find in band, so nothing on screen changed. It starts to matter
  as their marks grow.
- **The figure a page prints does not move.** The penalty decides where an item sits and
  how it sorts. The card still says the share of words the reader knows.

### An idiom is one word to know — 2026-11-05

targum-internal#614 (David, 2026-11-05, in chat): count ling-he's hand-picked multiword
expressions as one unit in running-word coverage. A reader who knows אחר and כך still
has to learn אחר כך, and a share that counts it as two known words says they know more
of the page than they do. It amends "The Library's bands count running words"
(2026-11-01).

- **The list.** ling-he chose 174 keys by hand on 2026-11-05 (about 164 expressions: the
  rest are DICTA's second spelling of the same lemma). Each was kept because a learner
  who knows every word in it still would not get its meaning from the parts: idioms
  (שם לב, מצא חן), fixed connectives (אף על פי, בכל זאת, אחר כך), set phrases (מה
  נשמע, כל הכבוד) and lexicalised compounds (בית ספר, עורך דין). It ships in the
  package as `units.tsv`: lemma keys, the written form, ling-he's glosses and notes, and
  nothing from any text or reader. A line added or taken out there changes the count
  at the next deploy.
- **Matched on the text's own words.** A unit is found where its lemmas come one after
  another in one segment of a Hebrew text's annotation, with nothing but a space or a
  maqaf between them. The longest is matched first. The `phrases` table is not used:
  it skips any run of function words, which drops many of the commonest units (אחר כך
  is there twice and in the library 356 times). Seven keys mean the expression only
  with a prefix (מכל מקום, בכל זאת, מצד אחד, מצד שני, מפעם לפעם, מעת לעת), and match only
  where the word carries it. Elsewhere a prefix is allowed and not required, so ובית
  הספר is still a school.
- **One key, two meanings, one unit.** A few keys cover two fixed expressions (על יד: על
  ידי "by" and על יד "next to"; על פה: על פי and בעל פה; על פנים; עם הארץ; יום טוב).
  Each counts as the unit wherever it occurs. Both readings are fixed expressions, and
  the lemmas cannot tell them apart.
- **The mark that counts is the expression's own.** A unit is known where the reader
  kept it as a phrase and marked the phrase known. The phrase's text is matched to the
  unit's written form, with or without a prefix. A unit not marked that way is not known
  in the marked share, even where every word in it is marked known, because the
  expression is what has to be known. The chooser's estimate gives an unmarked unit the
  product of its words' chances, a mark on each word winning as usual (known 1, being
  learned 0). So it is never more likely known than its rarest word. Nothing new is
  drawn: keeping a phrase and marking it is already on the Words page.
- **Where it counts.** A catalogue text's running share and the chooser's estimate, from
  the lemma index `catalogue-lemmas` writes at each deploy, and a text the reader built,
  from the counts cached beside its annotation. Each counts one running word an
  occurrence in place of its two or three. Not yet in web finds, whose pool keeps lemma
  counts and never the words in order, or in the record of finished sections. A word's
  own counts ("4× in Jonah") are unchanged: an אחר inside אחר כך is still an אחר.
- **What it costs.** Nothing is annotated, bought or renamed, and `SCHEMA_VERSION` and
  the annotator are untouched. Each built text's cached counts are read again from its
  annotation once, and the index is rewritten as every deploy rewrites it.

### Today's news is measured on the article where we have read it — 2026-11-05

targum-internal#615, Phase 3 of the comprehensible-input epic #617: "`search_sources`
scores the fetched body, not the headline". Until now the chat's and the connector's
`search_sources` measured each feed item on its title and up to four hundred characters
of summary. That told two of the same day's stories apart, and not much more: a headline
is a clipped register, and the article is what the reader would actually read.

- **Where the finds pool holds the item, its figure is the article's.** The news round
  (`finds/news.py`) has already read most of the same feeds' items whole, from the feed's
  full text or one fetch through the door, and kept their lemma counts
  (`find_lemma`). `search_sources` looks each link up in the pool (`pool.at_urls`). Where
  the find is kept, unexpired and measured (`score.Score.measured`), the item's
  `known_share` and `known_estimated` come from those counts, by the rule every page uses
  (`estimate.shown`: the marked share where our estimate would print the same whole
  percentage, otherwise our estimate). Nothing is fetched and nothing new is stored.
- **Otherwise, the headline, as before.** An item the pool does not hold, or holds
  unmeasured, is measured on its title and summary, exactly as it was.
- **The row says which.** Each item carries `measured_on`, either `article` or
  `headline`, so a model can say "about 92% of the article" only where that is true.
- **The order is unchanged:** reachable first, newest day first, then the share. The
  share is now the article's wherever we have one.

### The aim moves with what you finish — 2026-11-05

targum-internal#615, Phase 3 of the comprehensible-input epic #617: "Band offset learned
per reader from behaviour only (opens, finishes, skips, lookups) — no self-report tap"
(David, 2026-10-31, decision 4). It amends "What to read next teaches words that come
back" (2026-11-01), whose aim inside the band was the same 94–97% for every reader.

- **Why.** The research's 94–97% is an average. Some readers finish texts at 92% and
  enjoy the stretch; others set aside anything under 96%. The record of what became of
  each suggestion (clause 3.6, "What became of a suggestion is recorded", 2026-11-01)
  already says which texts a reader finished and which they set aside, and at what
  estimated share. Its stated purpose includes choosing the texts targum suggests.
- **Three aims.** The aim is moved by an offset: harder (−2 points, 92–95%), as it is
  (94–97%), or easier (+2 points, 96–99%). The floor (90%) and the too-easy line (99.5%)
  do not move, so the band itself never widens or narrows. Only the order inside it
  shifts.
- **What counts.** Every text suggested on Home's card in the last 90 days, in the
  language being chosen for, whose outcome is known. A text finished counts as a win
  for the aim its estimated share fell in when it was suggested. A text set aside by
  Something else, and never finished, counts as a loss. A text only shown, or opened and
  not finished, says nothing yet. A text in the band but under 94% belongs to harder,
  94–97% to as it is, and above 97% to easier. A "Show me something harder" pick and
  anything under the floor or too easy count for none of them.
- **How it is chosen: Thompson sampling.** Each aim's record is a Beta distribution
  (one plus its wins, one plus its losses), and "as it is" starts one win ahead. Each
  day one draw is made from each, and the aim with the highest draw is used for that
  reader that day. The draw is seeded by the reader and the day, so the card, Something
  else, More that fit you, Your Progress's "Texts at your level now" and Find me
  something all agree, and a reload never reshuffles them. Under six known outcomes the
  aim stays as it is. This explores without a randomness the reader can see: an aim
  that keeps being finished is drawn more and more often, and one that keeps being set
  aside fades.
- **Nothing is stored, and nothing is asked.** The offset is worked out from the record
  when a pick is made and is kept nowhere. A reader who has turned the record off, or
  erased it, has no outcomes, and so has the aim as it is. There is still no tap asking
  "too easy or too hard" (decision 4).
- **Not yet:** look-ups. Looking up more than the estimate predicts is the clearer sign
  of "too hard", but #586's pooled calibration is what makes the prediction worth
  comparing against.

### The words check in French and Russian — 2026-11-05

David, 2026-11-05 (targum-internal#628, French and Russian to parity with Hebrew; card
#631, lists #632): a new French or Russian reader takes the arrival's words check in their
language, as a Hebrew reader does. It amends "The arrival asks which words you know"
(2026-11-01), which asked Hebrew alone, and "The arrival is two questions…" (2026-09-19),
which kept Hebrew's level alone.

- **Where and how, as Hebrew's.** After the level, two rounds counted with the rest ("4
  of 5", "5 of 5"), then "Thanks.". Not sure leads into round one, Skip goes home, a tick
  is evidence only, and only the ticked words are kept (`checked`, one row a reader and
  language). The page, the rules and the round sizes are Hebrew's. The words are in the
  reading face, left to right, marked with their language. Italian, Aramaic and Yiddish
  still end on the level.
- **Each language has its own lists and its own version** (`check.LISTS`): six bands of
  eight real words in Hebrew's six windows of wordfreq's list, and sixteen made-up words,
  by ling-fr and ling-ru. One rule is new: no real word is an English cognate or an
  international loan (*famille*, *проблема*), so a tick means the reader knows the
  French or Russian word. **Russian's lists are a draft awaiting David's read.**
- **The level is kept on the CEFR ladder, each language its own.** The four sentences
  stand for A1, A2, B1 and C1, as Hebrew's stand for aleph, bet, gimel and hey, and are
  kept by the ids `a1` to `c2` (`Store.DECLARED_BY`). Each language keeps its own rung
  (`Store.declared_map`, "bet,ru:a2" in the one column, Hebrew's bare as it always was;
  in the browser `targum:declared` for Hebrew and `targum:declared:ru` beside it), so a
  Hebrew aleph reader who names "I'm just starting" in Russian keeps aleph, Hebrew's seed
  and the scene card (qa-claude on targum#1112). A rung is read only on its own ladder
  (`level.seed`, `charts.seed`). A measured rung still outvotes it. The You page has a
  row for each: Your Hebrew as before, and Your French or Your Russian while that
  language is learned, on the CEFR ladder in the arrival's sentences and never a code.
- **The rung the check gives** is the CEFR rung the estimate stands at, read as the
  vocabulary theta stands for among the commonest five thousand (`check.common_reach`).
  It places the first text and, labelled "From your words check", Your Progress's level
  until the marks reach one. **Calibrated, David, 2026-11-05:** it first climbed by the
  *expected* known words at the Rasch slope of 0.8 (`check.common_known`), which credits
  hundreds of words past a reader's vocabulary, and every band landed about one step high
  (A2's 1,350 lemmas came out B1). The ladder's figures count words *known*, so a band's
  own vocabulary now lands on that band, and an A2-sized vocabulary is A2.
- **Not yet measured.** Hebrew's bands came from Hebrew readers' answers; French's and
  Russian's come from the frequency list alone. Each language's placement is to be
  scored against its own small gold of known readers or ling-graded profiles, never
  Hebrew's, once readers have taken it.

### A text keeps the shape its edition gives it — 2026-11-04

David, 2026-11-04, approving the formatting mock ("I'd like targum to be better at
presenting texts in their original formatting"): each text looks like itself, its
structure and conventions as the source sets them, inside the one reader, while the word
cards, the line-by-line translation and the level figures work as before. Option A of the
mock; a second "as printed" view and a Mikraot Gedolot page wait.

- **A chapter is named as a chapter.** Where a chapter's heading is the work's name and
  the chapter's numeral ("משנה תורה, הלכות יסודי התורה ב׳", "בראשית א׳"), the plate reads
  the work once, in the reading face, and under it "פרק ב׳"; its translation reads
  "Chapter 2" ("Глава 2"). The heading's own words are not drawn, so they cannot be
  tapped; they still count, because nothing that counts reads the page.
- **Halakha and verse numbers are Hebrew letters** (א׳ ב׳ … ט״ו ט״ז) on a text in Hebrew
  letters that numbers itself: scripture, Mishnah, the Mishneh Torah, the siddur. In the
  reading face, in soft ink, in the margin where the digit stood. The row still answers to
  `#2:1`, and the number's label still says the full ref.
- **פ and ס are breaks.** An open parasha ends its verse with space and a hairline under
  it; a closed one with less space and a short hairline. The (פ) and (ס) themselves stay
  where the scribe left them, small and soft. They have always been in the text.
- **Poetry stands in its half-lines.** In Psalms, Proverbs and Job a verse breaks after
  the word that carries the etnachta, and the second line is set in. The te'amim already
  in the text say where; nothing is stored.
- **A paragraph is its sentences.** Sentences of one source paragraph sit closer together
  than the paragraphs do. Each is still a row with its own translation.
- **An edition's citations are its small type.** Where the edition marks a reference as
  a citation — Torat Emet's `<small>(דברים ו ה)</small>` — it is set smaller and in soft
  ink, and never takes the page's wash. Its words are still words: tappable, carded and
  counted (David). A translation's own references, "(Deut. 6,5)", are set the same way
  where the text is one of these editions.
- **A translator's footnotes come back as quiet notes**: a small raised numeral in the
  line, the note under the paragraph in the chrome's face, in soft ink. Glazer's
  Mishneh Torah first. They were dropped since 2026-09-08.
- **Rashi's catchword is bold**, as every printing sets it and as Sefaria marks it
  (decided 2026-09-22, built now).
- **What an edition marks is kept beside its words, never in them.** Citations, notes
  and catchwords are fields of the block, outside the text every stage is keyed to, so
  reading them costs a fetch from Sefaria and nothing else. A test pins that the text and
  its hash are byte-identical with and without them.
- **An article keeps its pictures and their captions, and its dateline** (new imports
  only, David: nothing already on the shelf is read again, because a caption is new text
  and new text is bought). A picture is copied beside the reader and never fetched from
  the publisher (§12, "A reader fetches nothing from any other site"). A caption is a
  line of its own, tapped and translated like any other, under its picture in soft ink
  and a size below the lines around it. The site's name after a dash ("… – ויקיחדשות") is not part
  of the title.
- **Two faults fixed on the way.** A row too tall for a page is cut between lines in each
  column, so a long halakha's English no longer runs under the foot of the page cut
  through a line. And a number with a dash, "72-73", is never broken across lines,
  where its halves were laid out backwards.
- **A scene's speakers are named** beside each line, as they already were where the
  scene's cast is on the machine: the name sits beside the line, never inside it.

### A text's figure is our estimate until your marks settle it — 2026-11-04

David, 2026-11-03, after the public-beta review of the same day (intermediate-abroad
F-01, F-02, F-07): home's card promised "Hebrew written for native speakers where you
already know 90% of the words" over a pick that said "7% known", and Your Progress listed
texts at 6–8% under "Texts at your level now". The chooser had picked each one on our
estimate (91–94%) and the page printed the marked share beside it, as "What is shown does
not change" (2026-11-01, in "The chooser estimates the words you have not marked") said it
should. **This reverses that line.** It amends "Known means marked, everywhere a share is
shown" (2026-10-11) and "Upload opens what the Library has, and says only what was
marked" (2026-11-03, below), and it holds the marked figure itself to marks only.

- **One figure per text per moment, on every page.** Home's card and More that fit you,
  Your Progress's "Texts at your level now", the Library's rows and cards (and so its
  shelves, and the "N you can read" each Texts by level row counts off them), the
  Continue cards, and Upload's quote all print the same figure for the same text and
  reader (`estimate.shown`).
- **Which figure.** The share the reader marked, where their marks settle the text:
  where our estimate, inside which a mark always wins, would print the same whole
  percentage. Otherwise our estimate. So a text the reader has read and marked through
  says what they marked, and a text they have never opened says what we estimate. The
  threshold is per text rather than a count of marks per reader: a reader with 3,000
  marked words still knows more of an unread article than they have marked, and a count
  would bring the 7% back for every reader past it. It is the printed point itself, the
  finest step any page shows (`level.known_percent`), so nothing needs tuning.
- **An estimate always says it is one.** Short: "About 93% (our estimate)", the label
  quiet beside the number. In a sentence: "You know about 93% of the words here (our
  estimate)." Exact percentages, never a count in ten. The marked figure keeps its words,
  "93% known" and "You know 93% of the words here.", and still counts marks only
  ("Known means marked" stands for it).
- **The first pick says it too.** Home's card left the share off a reader's first pick so
  it never said "0% known"; our estimate is what the line above the card promises, so it
  is drawn on the first pick as well.
- **Upload estimates as the chooser does.** A pasted text nobody has built is estimated
  token by token, each token the reader has not marked counted as the chance they know it
  (`level.expected_share`), so a reader with no marks yet is told our estimate rather than
  nothing.
- **The chat and the connector use the same estimate** (`chat/tools.py` `_known_figure`,
  for `search_sources` and `describe_source`): the commonest words are no longer counted
  as known for everybody. A tool's row says `known_estimated` beside `known_share`, and
  the model is told to say an estimate as the card says it.
- **What does not change.** The reader's own bar ("N of M known"), the finish box and
  every figure about the reader rather than a text count marks only. Pages that still
  print the marked share for a text of the reader's own (a playlist's rows, Your targums'
  meters, a contents page) are the next to follow. *(Amended 2026-11-15 for the reader's
  bar and list line: "A reader says our estimate until anything in it is marked",
  above.)*

### Your level comes from your words check until your marks reach one — 2026-11-04

David, 2026-11-03, from the same review (F-05): a reader who said "I read the news with
help" and passed the words check was told "Start with beginner texts. 312 words to א׳".
**This reverses** "the measured rung and never the declared one" for the foot line ("Your
level leads with what you can read", 2026-10-28) as far as the words check goes, and "No
page prints it" in "The arrival asks which words you know" (2026-11-01).

- **What shows.** Until the reader's marks reach a rung, Your Progress's Reading level is
  the rung our estimate stands at after the words check (`Handler._check_rung`, the one
  `/account/check` answers the arrival with), labelled "From your words check" under the
  letter. It has no bar and no words to go, since those are counted off marks; the week-one
  Start card ("Start with beginner texts", the words to aleph) is not drawn beside it.
- **Then the measured rung, as before**, once the marks reach one, even where it is lower
  than the check's.
- **Never the rung only said.** A reader who skipped the check, or took it against lists
  this targum no longer has, or stands under aleph by it, sees the page as before.

### On a phone the AI Assistant is in the bar — 2026-11-04

David, on a 390px phone (2026-11-04): the floating "AI Assistant" pill above the four
places took a whole row and covered the page. It amends "The AI Assistant's pill joins the
band at the foot" (2026-10-12) and §13's pill "above the bar".

- **On a phone nothing floats over the page.** Under 40rem the pill and the band it stood
  in are not drawn; the glass at the foot is the four places again, and a page keeps the
  bar's 4rem at its foot rather than 8rem.
- **The AI Assistant is an icon in the top bar, beside the bell**, where a desk keeps find
  (find is a row in the account's sheet on a phone). It is the pill's own speech-bubble
  glyph (§7), drawn as the bell is: soft ink, the teal wash on hover and while the sheet
  is open, the teal focus ring, and a 44px reach under a thumb, set far enough from the
  bell that the two reaches do not overlap. It opens the same sheet, and focus comes back
  to it when the sheet closes.
- **Its name is still "AI Assistant"** (`nav.talk`), as its label and its tooltip. No
  word is written beside it: "AI" squeezed the language's badge to "B…" at 390, and "AI
  Assistant" ran over the badge at 390 and the chevron at 360. The bar's other icons
  carry no word either.
- **A desk is unchanged**: the icon is not drawn above 40rem, and the pill stays at the
  window's foot with its room (2026-10-09, 2026-10-23). The reader is unchanged too: it
  never had the pill, and Talk to targum about it is a row of its ⋯ menu.

### A text whose licence asks says we changed it — 2026-11-03

CC BY 4.0, CC BY-SA 4.0 and CC BY-NC(-SA) 4.0 ask anyone who shares an adapted work to
indicate the changes, and the 3.0 deeds ask an adaptation to say what it adapted. Every
text targum serves is adapted: we point it and annotate it. David decided on 2026-11-03
that such a text says so.

- **The line is "Vowel points and notes added by targum"** («Огласовки и пояснения
  добавлены targum», a draft). It follows the edition's licence in the reader's foot
  ("Hebrew from … · CC BY 4.0 · Vowel points and notes added by targum") and in the
  Library page's source section, and follows a find's licence where a find joined the
  library.
- **The licence string decides** (`licensing.changes_owed`): any Creative Commons licence
  with the Attribution element, Sefaria's unversioned "CC-BY" included. Public domain,
  CC0, targum's own writing and the State's attribution-only free use say nothing.
- **A translation of ours needs no such line**: it is already credited as targum's.
  Readers pick the line up on the routine rebuild, which spends nothing.

### Upload opens what the Library has, and says only what was marked — 2026-11-03

From the same beta review (F-03, F-04, F-07, S-03).

- **A pasted link to a text the Library has built is opened, never priced.** Where the
  link is a catalogue text (a YouTube link is its `video:` id in any spelling) built on
  the shared shelf or the reader's own, Upload says "{title} is in the Library, ready to
  open. It uses none of your credits." with Open (`/open/<id>`) and "Translate it anyway",
  which still prices a copy of one's own. The Khan video Home had suggested was quoted
  "Uses 14 credits".
- **Upload's share is marks only**, as every other share is ("Known means marked",
  2026-10-11; "No word is assumed known", 2026-10-12). It counted the commonest words as
  known for everybody, a leftover of targum-internal#244, so a reader who had marked
  nothing read "You know 34% of the words here". With no word marked it says nothing,
  as home's card does. *(The chat's and the connector's measures of a feed item or a page,
  `chat/tools.py` `_known_forms`, still count the commonest words; they rank items for a
  model and are left for David.)* *(Since 2026-11-04 Upload prints our estimate where the
  marks do not settle the text, and the chat's measures use the same estimate: "A text's
  figure is our estimate until your marks settle it", above.)*
- **From gimel up, the arrival's first text is a real one.** "Everyday conversation" is
  answered by the scenes, and for a reader who said they read the news with help and
  passed the words check it opened "In the elevator". Past the scenes (`PAST_THE_SCENES`,
  home's own line) a scene is the first text only where nothing real answers.

### An older Hebrew waits until it is asked for — 2026-11-03

The public-beta review of 2026-11-03 walked a B1 reader abroad who chose Everyday
conversation, News, Science and Food. Home's card offered Esther under "where you already
know 90% of the words", and Something else walked on to Haggai, Ecclesiastes, Brenner, II
Kings and Genesis; Your Progress listed Esther and II Kings under "Texts at your level
now". It amends "The chooser estimates the words you have not marked" (2026-11-01) and
"What to read next is chosen on running words" (2026-10-31).

- **Why it happened.** `estimate.py` reads every word's difficulty off the modern
  frequency list, and an older text's words are mostly common ones: on the box's index a
  reader at the words check's B1 is estimated at 91% of Esther and 90% of Genesis, in the
  band. What makes them hard is the register (forms, syntax, senses), and the model has no
  feature for it. Something else then chose "another kind or collection" in the same
  tier, which was the Tanakh.
- **The rule.** A text in an older register (biblical, rabbinic, medieval, revival) waits
  for a reader who has not opened that register: it ranks after every other text, under
  the floor and unmeasured included, so it is never offered as at their level and is still
  offered where nothing else is. It is never in More that fit you, never in Your
  Progress's "Texts at your level now", and never in Show me something harder unless a
  chip the reader chose takes its register (Religion).
- **What opens a register.** "Torah and Judaism" on arrival opens the Tanakh, rabbinic and
  medieval Hebrew (the Religion chip's three). A text of the reader's own in that
  register, or a catalogue text the page says they opened or finished, opens its own
  register. A register asked for by name (the connector's `register`) opens itself.
  Revival-era Hebrew is opened only by reading it.
- **What does not change.** The Library still shelves every register, labelled ("An older
  Hebrew says which it is", 2026-10-25), and the arrival still opens a Torah and Judaism
  reader on scripture. The estimate itself is unchanged; a register feature in it would
  be the better fix, and needs measured readers of older Hebrew first.

### A reader's chrome is the reader's language — 2026-11-03

A reader's menus, its card's labels and its notices were said in the language of the
text's first translation (targum-internal#184). Most of the library has only English
lines, so a reader whose interface is Russian opened most of it entirely in English: the
bar, the word card ("Root", "Binyan", "Dictionary"), the list, the player and `<html
lang>`, with 860 Russian reader lines in the catalogue that never reached it (beta review,
2026-11-03, R1). David approved the fix on 2026-11-03: the chrome follows the reader, the
meanings follow the text.

- **The chrome is the reader's interface language:** the one pressed for (`?lang=`), else
  the account's, by the same rule as every desk page. Which translation the text carries
  no longer decides it. A visitor who is not signed in and pressed nothing gets the page
  as it was built, which for a portion, a day or an issue is the language its address
  already chose (`-ru`).
- **The meanings stay the text's.** A word means what the text's translation has it mean,
  in that language. A Russian card over a text with only English meanings shows the
  English meaning and says, quietly, under it: «Значения слов в этом тексте пока на
  английском.» ("This text's meanings are in English for now."). Nothing is bought to
  make it Russian. *(Amended 2026-11-14 for one choice: a reader who chose
  meanings in the language itself gets them bought a tap at a time through `/gloss`,
  never by a build; see "Meanings in the language itself, bought a tap at a time".)*
- **A reader is still written once, in its first translation's language,** so it opens
  as it did from a disk, from a saved copy and from an older server. The places that
  would read differently in another interface language are recorded in a comment after
  `</html>`; the server puts the reader's words in those places as it sends the page
  (`render/chromed.py`) and drops the comment. The Russian script lines and the Cyrillic
  cut of the chrome's face are named in that comment rather than carried, so a page on
  disk grows by about 4 kB. A page written in the reader's own language is sent exactly
  as it is on disk. A saved copy keeps the chrome it was saved in.
- **It reaches a reader on the routine rebuild,** which reads every text from the cache
  and spends nothing. A page written before it has no comment and is served as before.

### Russian says a cost in minutes and a balance in points — 2026-11-03

*(Superseded on 2026-11-09 by "Russian says every credit amount in points, and minutes
only for a duration", above: a cost is points now too. «Кредит» stays out.)*

«Кредит» is a bank loan in Russian, so «Займёт 12 кредитов» read as borrowing. David
decided on 2026-11-03: the Russian interface keeps the credit as a unit and stops naming it.

- **A cost is minutes.** What a press takes, a set's total, a subscription's estimate and
  its monthly cap: «Займёт 12 минут», «Всего займёт 3 минуты», «около 8 минут на новое»,
  «Лимит — 60 мин в месяц». A credit is a minute, so the number does not change.
- **A balance is points.** What the month has left, a plan's allowance and a top-up:
  «Осталось 12 баллов», «480 баллов в месяц», «60 баллов». The rate line joins the two:
  «Один балл — это минута аудио или видео».
- **Every count takes its form.** 1 минуту, 2 минуты, 5 минут, 21 минуту; 1 балл, 3 балла,
  11 баллов. A sentence with two numbers puts the noun before each colon («Нужно минут: 45,
  а баллов у вас осталось: 12») so neither number can take the wrong form. English still
  says credits everywhere. The Russian lines are drafts until David reads them.
- **Except on the confirm page, where the cost is points** (David, 2026-11-03, the same
  day). The connector's confirm page says its wait in minutes («Будет готово примерно через
  7 минут») right beside the cost, so a cost in minutes there read as a second wait. There
  it says «Займёт 12 баллов» (1 балл, 2 балла, 5 баллов). Every other cost stays in minutes.

### A spending press says what it spends, and a stop link says what it stops — 2026-11-03

From the beta review of 2026-11-03 (David approved the P0s and the top P1s):

- **The connector's confirm page counts as the rail charges** (`builder.credits_of`): any
  part of a minute is a whole credit, as on the Add card and the set page. It rounded, so an
  80-second clip read "Uses 1 credit" and was charged 2.
- **A refusal with credits left says so.** The rail refuses whenever a recording would pass
  the month's allowance. Where any is left the refusal says "It needs 45 credits and you
  have 12 left. They reset on {date}." and not "You've used this month's credits", which
  is said only at none. This is the one refusal that quotes figures (2026-10-09 asked for
  none), because a refusal that contradicts the card above it reads as a fault.
- **The chat's build card presses "Confirm"**, as the connector's page and the Add card do.
  It said "Open this" on a press that spends.
- **A per-item Unsubscribe in the daily mail says it ends the subscription.** The press
  turns the subscription off, so a channel, podcast or topic stops getting ready as well as
  being mailed about. Its page asks "Stop {name}, and the mail about it?" under "Your
  subscriptions"; only a series keeps "Stop emails about {name}?" under "Series you follow".
  A channel is never called a series.
- **Out of credits is headed as such** on the connector's confirm page: "Not enough
  credits for this one" with what is still free under it, not "We can't make this one",
  which is kept for a text that failed. Telegram's build button says "Confirm" too.
- **Draw cover is the operator's.** One press ran a paid image job, up to one a chapter,
  with no cost said and no confirm, so a reader's Library row no longer offers it and
  `/cover` refuses anyone but an admin (or nobody signed in on a machine somebody runs
  themselves).

### The classical shelf is found by its names, and its headings are labels — 2026-11-03

The second half of the advanced-study review (AS-08, AS-10, AS-20, AS-23).

- **A search knows what a classical shelf is called.** Each row on the Tanakh, Aramaic,
  Mishnah and Halakhah shelves is also searched under its shelf's names
  (`catalogue.SHELF_NAMES`): "Rambam", "Maimonides", "Mishneh Torah", משנה תורה and רמב״ם
  find the thirteen sections. The same goes for the connector's `find_text`.
- **A search for the Talmud is told it is not here.** The Talmud's name, or a daf ("Bava
  Kamma 2a", "ברכות ב."), gets one quiet line above whatever else was found: the Talmud is
  not carried because its only free Hebrew is ShareAlike, and the Mishnah is
  (`search.asks_for_talmud`).
- **A tractate's contents page says "Tractate".** A Mishneh Torah section says "Mishneh
  Torah", an Aramaic translation says so, and nothing classical is called a "Book".
- **A classical text's headings are labels.** In a `sefaria:` text, "משנה ברכות א׳", "רות
  א׳" and "ראשון" are not tapped or counted as words. "משנה" at the top of every chapter
  had opened a card saying "verb · to change".

### The classical shelf names its sources and stands each work under its own name — 2026-11-03

The beta review's advanced-study pass (AS-01 to AS-06, approved by David on 2026-11-03)
found the shelf a scholar would distrust: CC BY texts shown with no credit, a header
that disagreed with the page under it, and a Tanakh row full of Mishnah.

- **Every text names its edition and everything published beside it, with the licence
  linked.** The reader's foot says which edition the text is ("Hebrew from Torat Emet 357,
  via Sefaria · Public Domain") and whose each rendering is ("English from …", "Onkelos
  from …", "Rashi from …", "Rashi · English from …"), from the catalogue's `credit`,
  `licence` and each rendering's own. The Library page says the same under "Hebrew" (or
  the text's language) above "Translation", and "Beside the verse" for Onkelos and Rashi,
  linking the page each claim was read from. A Creative Commons licence links its deed;
  Sefaria's unversioned "CC-BY" links the 3.0 deed, as Sefaria's own pages do. A reader
  links only the deed, because it carries no address but the pinned few; the source page
  is on the Library page. A portion, a haftarah and a daily page are credited from the
  book they are cut from. The licence string is shown as the source wrote it.
- **A weekly portion is headed with its own range.** Hebcal's line for one Shabbat carries
  that Shabbat's special maftir ("Genesis 37:1-40:23; Numbers 7:1-17"), which no aliyah
  includes; the page, the title, the catalogue row and its blurbs keep the portion's own
  range. A festival's line is several readings that are all read, and keeps them.
- **A portion's name is pointed as a heading.** Five names Hebcal gives in their in-verse
  form are replaced from a hand-checked table (`calendar.POINTED_NAMES`): חַיֵּי שָׂרָה,
  פְּקוּדֵי, שְׁמִינִי, תַּזְרִיעַ, נָשֹׂא. The other forty-nine stay Hebcal's.
- **An aliyah is called an aliyah.** "Aliyah 1 of 7" and "End of aliyah 1 of 7" on a
  portion, never "Chapter".
- **The Library stands each classical work on its own shelf.** Tanakh (Psalms and Isaiah
  with it, not under Poetry), Aramaic translations, Mishnah and Halakhah, each under its
  own name, wherever a text's kind is named (`catalogue.shelf_of`). Every other text keeps
  its kind, and `prose` is "Prose" for a reader's own text. `/library/k/he/prose` still
  answers, with the Tanakh.

### A stranger is told the door is by invitation before they knock — 2026-11-03

The beta review of 2026-11-03 (surface audit PUB-02, PUB-03, PUB-05, PUB-06, RDR-01, RDR-02,
LIB-R03, LIB-H03; the beginner's B-02 and B-03) walked in as somebody with no account and
found the front door promising what it could not keep. David decided the same day that
the beta stays invitation-only for now: the waitlist and his Let in, no open sign-up
(#485 waits). So every door a stranger reaches says that, and says it first. With open
signup on, "When the door is open, every door says so" (2026-11-10, above) holds instead.
*(Amended 2026-11-14: David opened signup to anyone, by Google and the mailed link
together. The switch goes on only on his word, after #477's finish items and a live test.
Until then this entry still draws the doors. See "Sign in with Google goes live, and
signup opens to anyone".)*

- **The try box promises no wait.** "Ready in about 4 minutes" went with a link a stranger
  pasted, beside a form that only joins a waitlist; the build comes when they are let in,
  which may be weeks. The box says what the link is, and then "Join the waitlist and
  we'll have this ready for you when your turn comes." The link is still kept with the
  address and built when the operator lets them in (2026-10-01).
- **Just joined, the heading is "Check your email".** "You're on the list" was said before
  the address was confirmed, and an unconfirmed address is never let in. The page says the
  same sentence whatever state the address is in, as it did, so it still cannot be used to
  ask who is waiting.
- **Sign in says it is by invitation before an address is typed.** "New here? Join the
  waitlist" stands under the heading while the front door takes an address, and the line
  under it says the same link sets up the account of somebody invited. The refusal's
  "Join the waitlist" is a link to the front door's form. *(Amended 2026-11-14:
  from the invitation's own link, `?invited=1`, the page leads with signing in and the
  waitlist line is not shown; see "The invitation's link leads with signing in".)*
- **A text's public page wears the front door's bar, and its press is the waitlist.**
  Every shelf row and search result lands there, and "Read it" went to a sign-in that
  refuses anyone not invited. While the front door takes an address the press is "Join the
  waitlist", "Free to read once you're in." beside it, and under it "Already invited? Sign
  in to read it". With the front door shut it is "Read it", as before.
- **A signed-out reader says so once, with its press.** Public shelves let a stranger open
  a reader, and the marks they made stayed in this browser with nothing to say so. One
  quiet line under the bar: "Sign in to keep the words you mark", and "New here? Join the
  waitlist" beside it while the front door takes an address. A word with no meaning
  offers "Sign in to look this up" where it showed a disabled "nothing saved".
- **The front page's "% known" is somebody's, and says whose.** "You know 80% of the words
  here" was said to a stranger who has told us nothing. The demo says "this learner knows
  80% of the words", the drawn Add answer "of its words you've marked as known", and the
  library's four cards "80% known" over one quiet line: "Shown for a learner who knows
  2,000 words. Once you're in, each text is measured against the words you mark."
- **Tell us is the last row of the reader's ⋯ menu**, for a reader with an account. It
  adds a fourth place to "Tell us is a row in the menu and a press on every fault"
  (2026-10-18): the reader has no account menu, so on the page the beta reads most it was
  reached only after a fault.
- **Home's one card always has a line and a press.** A look that the server has lost (a
  restart or a deploy in the middle of it, answered 404) says "We lost that search. Try
  again." with Try again, where it polled on for three minutes and froze on "Looking on
  the web.". A first ask that fails says "We couldn't find one for you just now." with Try
  again, which asks the same again. No suggestion says "No new text is 90% known for you
  yet." with Topic; a suggestion already under Continue says so with Topic. While the
  first ask is out the card says "Looking…".

### A targum is said once, on the first home and in the invitation — 2026-11-03

The beta review (LIB-H01, ACC-12, ACC-41, PUB-21) found that nothing anywhere says what a
targum is, though the first page after sign-in and the nav's second entry are "Your
targums". This reverses one line each of "Your targums has tabs, says what a targum is,
and folds a series" (2026-09-26, amended 2026-10-08) and "Home is Your targums, and
Continue leads it" (2026-10-08), which took the drawn definition off the page because
"the arrival's welcome already says what targum is". It does not: every line of the welcome asks about a
language, topics or a level. David approved the fix on 2026-11-03.

- **Home, with nothing in it yet,** says under "Nothing here yet. What you open or upload
  appears here." one line more: "Each text, video or podcast you open becomes a targum:
  the original, its translation and a card for every word." It goes with the first thing
  opened, as the line above it does.
- **The invitation says it too:** "Each one you open becomes a targum, with its
  translation and a card for every word, and waits for you in Your targums."
- **One name on home.** Its waiting, slow, failed and offline lines said "your texts"
  under a page called Your targums, though many of them are videos and podcasts. They say
  "your targums" now. Russian calls the page «Ваши тексты» and its lines «тексты», and
  keeps both: the Russian never coined the noun.

### The ulpan letter says what it is, and a binyan what it does — 2026-11-03

David, 2026-11-03, on the beta review's ACC-29: a reader's level showed "ד׳ · About B2",
with "Ulpan level" only in a visually hidden span. Many learners are outside Israel and
have never been to an ulpan, and nothing said what the letter's scale is. This reverses
one line of "Your level, v3" (2026-10-29), "No ulpan explainer", and only that line.

- **"Ulpan level ד׳ · About B2".** "Ulpan level" stands before the letter on its baseline,
  in the cefr's size and `--ink-soft`, hidden from a screen reader, which still hears
  "Ulpan level dalet" from the hidden name. The letter keeps its step and its face.
- **Under the card, the scale in one quiet line**, the copy audit's own (2026-09-28): "Ulpan
  classes in Israel go from aleph, for beginners, to vav." A language on the European
  scale says "The European scale goes from A1, for beginners, to C2." (David, 2026-11-18:
  "A guide, not a placement." is dropped from both, and "run" is "go".)
- **A binyan on a word card says what it usually does**, as a noun's mishkal has since
  2026-11-02 ("A noun's card names its root and mishkal"): "פִּעֵל · often doing it actively
  or with force", in the same soft ink after a middle dot. Seven lines, one a binyan, each a
  tendency and so "often" where it is one; pa'al is "the basic pattern", and pu'al and
  huf'al are named as the passives of pi'el and hif'il.
- **The Grammar tabs keep "Binyanim | Mishkalim"** (2026-11-03, "What next is quick to take
  in"). "Verb patterns · Binyanim" was proposed and waits on David.

### A chapter says "פרק א׳", and the work is named once — 2026-11-03

A numbered text from Sefaria heads every chapter with the whole work's name and the
chapter's numeral: "משנה תורה, הלכות יסודי התורה א׳", "משנה ברכות א׳", "רות א׳". Those were
the parts' titles, so the contents page said the work again on every row, under the same
name at the top, and the English ("Mishneh Torah, Foundations of the Torah 1") read like a
volume number. David decided on 2026-11-03: the work is named once at the top, and each
part says which chapter it is.

- **"פרק א׳" on a Hebrew or Aramaic text, "Chapter 1" on an English one, «Глава 1» on a
  Russian one.** Said in the text's language, like the heading it stands for, not in the
  interface's. It reaches every place a part's title is drawn: the contents page (where a
  label stands as the row's kicker over its first line, 2026-10-08), the tab's title, Next
  and the previous part, the print page and "About:" in the chat. The reader's bar says
  it beside the work, where there is room for the English title too.
- **A part is a chapter only where its verses say so.** The heading must end in the
  chapter's numeral and the part's first verse must be that chapter (`render.chapter_label`),
  so a daf, an aliyah, a part cut for length and any heading that happens to end in a
  letter keep their own titles.
- **Only the label.** The heading inside the text still reads as Sefaria wrote it, with its
  words and its translation, because it is text: changing it would change the document's
  hash and buy its translation again. Nothing stored moves, no id changes and nothing is
  annotated again. A reader shows the new label once it is written again, which
  `targum rebuild` in every deploy does without spending anything.

### A suggestion never starts a series in the middle — 2026-11-03

David, 2026-11-03, offered part 2 of a YouTube video on home's "One to try next": a
suggestion never drops a reader into the middle of a series. The video was "מצאתי את
הפלאפלים הכי זולים בישראל חלק 2!!! (דרום הארץ)", pooled the night before by a live look
for the Israel chip, with no part 1 anywhere in the pool; nothing in the chooser knew a
part from a whole. This holds on every suggestion path: home's pick ("One to try next" and
"Read one at N% known"), More that fit you, Read next (`suggest_next`, so the chat and the
connector's `find_text` with no query too), over the shelf and the pool alike.

- **Part N only after part N−1.** A numbered later part is suggested only where the reader
  has opened the part before it: built it (a find, or a text on their own shelf), or the
  page says it is finished or in Continue (a shelf text). Then it is the natural next.
- **Otherwise part 1, in its place.** Where part 1 of the same series, from the same
  publisher, is in the list being chosen from (so it already cleared the floor, the
  credits and everything else), it takes the later part's place, if it fits as well.
  Where it is not there, or does not qualify, the series is left out; a later part is
  never suggested on its own. Part 1 is looked for in the pool and on the shelf only:
  finding it on the channel or the feed would be a fetch, and a suggestion fetches nothing.
- **A part is said, never guessed** (`parts.py`). Part or episode wording with a number in
  Hebrew, English or Russian ("חלק 2", "חלק א'", "החלק השני", "פרק 3", "עונה 3 פרק 14",
  "Part 2", "Part Two", "Part II", "Ep. 3", "S2E3", «Часть 2», «вторая часть», «Серия
  3»), a bracketed "(2/5)" (never "(n/10)", which reads as a score), or a podcast feed's
  `itunes:episode` and `itunes:season`. A year, a date, "Toy Story 2", "Psalm 20", "2
  Samuel 9", a book's chapter ("Глава I", "מאמר שני") and the word with no number of its
  own ("חלק מהציפורים", "part-time", "ופרק ג" mid-sentence) are no part. "The last part"
  ("החלק האחרון") is a later part whose number is unknown, so it is only ever replaced by
  part 1. The parts of one thing share a key: the title's words before the marker, or the
  show's name where the marker leads the title. Every doubt leaves a part out, never in.
- **An episodic podcast's numbers are a counter.** A feed that says
  `<itunes:type>episodic</itunes:type>`, whose episodes Apple defines as "intended to be
  consumed without any specific order" (most of Kan's), is not held to "פרק 189" or
  `itunes:episode` 189; only part wording counts there. A serial feed, or one that says
  neither, is held to its numbers. A trailer or a bonus episode is never a part. This is
  the one reading of David's rule that keeps the talk shows; reversing it is one line in
  `parts.of_episode`.
- **targum's own parts too.** A recording cut into parts ("One press gets the whole video,
  a part at a time", 2026-10-07) is one text whose sections are its parts, so Read next's
  passage slot ("Try chapter 3 first") is offered only for a text, never for a recording.
  The dialogues keep their own order (`next_scene`) and are not a series here.
- **What it keeps.** A find's series key, part and season (`find.series`, `part`,
  `season`; schema 60). A find pooled before has part −1 and is read off its title; the
  podcast round writes what its feed says the next time it reads the feed. Nothing about
  the reader is kept: what they opened is read from their shelf at the moment of asking.
- **No copy change.** The card offers part 1 by its own title, which already says "Part 1"
  where the video does.

### A YouTube find is offered only when YouTube is in reach — 2026-11-03

David pressed a YouTube find on home on 2026-11-03 and the build failed at once: the
residential proxy had run out of traffic, so every YouTube fetch on the box failed, and
the card blamed the video ("YouTube wouldn't give us that video. You can upload the video
file instead.") twice, once after a stray ": ".

- **A proxy refusal is ours.** Where the way out refused (a `ProxyError`, `Tunnel
  connection failed`, `407 TRAFFIC_EXHAUSTED`) the reader is told "We can't reach YouTube
  right now. Try again later." (`video.egress-down`), with no upload door: nothing about
  the video was learned. Only the backup egress is tried after it; the same proxy is not
  asked four times. Out of traffic, the operator is mailed (`alerts.credit_ran_out`).
- **Out of reach, YouTube is not offered.** For ten minutes after a proxy refusal, home
  holds back YouTube finds and a YouTube link's quote says the same sentence; then one
  metadata-only look at "Me at the zoo", beside the request and never in front of it,
  decides (`video.youtube.reachable`). The finds stay in the pool.
- **A find whose video was refused leaves the pool for everyone** (`screen = refused`,
  `finds.pool.retire`), after every route was tried: the next reader is not offered the
  same refusal. A proxy refusal never retires a find.
- **A failed build says what failed once.** The bell's row reads "We couldn't get {title}
  ready." and, opened, the reason and "Nothing was used." under it; with no reason of its
  own, "We couldn't get it ready." is said once, not twice.

### What next is quick to take in: the gap and the two lists first, the grammar in tabs — 2026-11-03

David, 2026-11-03, answering the What next tabs mock ("way too huge and hard to get
through"). It amends "What next leads with your biggest grammar gap" (2026-10-30) and
"The Mishkal list beside the Grammar grid" (2026-11-02), which stood the grid, the list
and their notes between the headline and the two lists, so a reader scrolled 1,100 to
1,650px of grammar to reach the words and texts they could act on.

- **Before any tap, the gap and the two lists.** The headline ("Your biggest gap:
  הִתְפַּעֵל verbs"), its sentence with the pattern's gloss and the two words met, then
  "Words you keep meeting and don't know yet" and "Texts at your level now". The gloss and
  the examples stay with the headline they explain; moving them into the tab to shorten
  the top was mocked and not taken.
- **The grammar sits below, one grid at a time.** A hairline, then "Grammar", which stays
  the heading, with **Binyanim | Mishkalim** as its `.seg`, as Week | Month is. They are
  real tabs (`role="tablist"`, arrows, Home and End), so a screen reader says the tab and
  its panel. The Binyanim tab is the Grammar grid and the Mishkalim tab the Mishkal list,
  each as it was: exact percentages, the floors and their notes, the weakest row outlined,
  a square opening its words under its own table. The Mishkal list keeps its two columns
  of rows.
- **The tab of the headline's gap is open, on every load.** A binyan gap opens Binyanim, a
  mishkal gap Mishkalim, and with no gap named, Binyanim. The reader's choice is never
  remembered (David): the page always opens on what the headline says. Changing tab shuts
  an open list of words, so one is open at a time across the two, as before.
- **With one kind only there are no tabs.** A machine without `roots-he.json` sends no
  Mishkal list, and "Grammar" stands over the grid alone. With neither, the two lists
  stand alone under the old title, as before.
- **The block keeps its place** in the page, third, after "How you got here". Nothing here
  feeds a headline number, as before.
- Measured on the built page with one reader's made-up record: What next went from 2,322
  to 1,488px at 390, 1,353 to 986 at 1024 and 1,468 to 1,071 at 1440, and the two lists
  now start about 210 to 240px into the block instead of 1,040 to 1,660.
- The panel headings "Mishkal" and the inner "Grammar" gave way to the tab names;
  `progress.gap.mishkal` left the catalogue. The Russian «Биньяны» and «Мишкали» are
  drafts and wait for David's read.

### The open web is searched each night, on the forty topics — 2026-11-03

David, 2026-11-03 (targum-internal#622, slice D of the web-discovery plan): each night
Anthropic's web search looks for real Hebrew pages on the forty topics of "Find me
something", and what it finds is scored and pooled like every other find. It replaces the
card's Brave Search and MediaWiki plan (David, 2026-11-01: Anthropic over Brave; MediaWiki
came back beside it on 2026-11-05, "Hebrew Wikipedia and Wikivoyage come back"), adds a
source to "A web find is a pasted link targum found" (2026-10-31) and changes no rail.
Behind `TARGUM_FINDS_WEB` until it is switched on.

- **The queries are the chips' own phrases.** One search for each topic's fixed Hebrew
  phrase (`chips.CHIPS`, ling-he's), nothing else: no reader, no level, no word anybody
  typed. The model only runs the search, one to a call, and is shown nothing but the
  query. What is kept is the search's own result list (address and title), never a word
  the model wrote. A night starts where the last one stopped, so every topic comes round
  even when the cap stops a night short, and a query a live look bought in the last
  twenty hours is not bought again.
- **A dollar a night at most, inside the month's budget.** Each call's cost is counted
  from what the API reports it used, the searches at $0.01 each and the tokens at the
  model's price, and written on the run as it is spent. A search does not start unless
  the night has room for the dearest call yet seen (at least 6¢), so the night stops
  before $1, never after it. The night's dollar is also paced against the month: never
  more than what is left of `TARGUM_FINDS_BUDGET_USD`, less $10 kept for the other
  sources, shared over the days left in the month. At the default $55 (David,
  2026-11-06; it was $30, about 65¢ a night) that reaches the dollar. The model is
  Claude Haiku 4.5, the cheapest that takes the search tool, at about 2.5¢ a search.
- **Russian has its own fifty cents a night** (David, 2026-11-06), on top of Hebrew's
  dollar, which Hebrew keeps whole: $1.50 a night at most across the two. Neither draws
  on the other's: a language's night stops at its own cap, a run killed partway counts
  against its own language, and Hebrew runs first. Each is paced against its own share
  of the month: Hebrew exactly as it was before Russian had a night, whatever Russian
  spent, and Russian only from what Hebrew's pace can never reach, so Hebrew's month is
  never less than it was and no month passes the budget. The default budget is $55
  (David, 2026-11-06, up from $30): less the $10 kept for the other sources, a
  thirty-day month gives Hebrew $30 and Russian $15, and a thirty-one-day month Hebrew
  $31 and Russian $14, about 45¢ a night. At $30 or $40, Hebrew's $20 or $30 fills the
  month and Russian gets nothing. The budget is money, not the YouTube quota: Russian's
  YouTube round still runs on the units Hebrew's leaves.
- **The pages are read direct and let go.** Each page is fetched once, straight from its
  site and never through the paid proxy, only where its robots.txt allows, never from a
  host that refused us, at most five from one host a night. The host and word screens,
  "too short" and "one article pooled once" are the hourly round's. The pool keeps the
  address, the title, the outlet, the day it was published where the page says, and the
  lemma counts: no text.
- **The card names the outlet and the day** (2026-11-02, "A suggested text says where
  it comes from"): the publisher's name where `sources.json` lists the site, else the
  site, and the day the page itself states. A page that states none shows no day rather
  than the night it was found. A find whose licence clears the bar joins the library
  when a reader opens it, by the same path as any find; nothing is added for it.
- **Counted into the tables, under a register of its own.** A web find, from a live look
  or a night, still counts as news, social, video or podcasts where its host says so.
  Every other web find now counts under `web` instead of not at all, which amends "Public
  finds count into the yardsticks, as counts" (2026-11-01). A blog or a shop still never
  counts as news. `web` is not on the card's picker; it is counted, not offered.
- **On a timer of its own**, at 00:10 UTC, stopping itself after 45 minutes: clear of
  the YouTube round at 01:00, the feed count at 01:30, the podcasts at 02:00, and done
  well before the tables sweep at 02:30 counts what it found.

### A suggested text says where it comes from, and a find with an open licence joins the library — 2026-11-02

David, 2026-11-02, approving the mock: every suggested text says plainly where it comes
from and lets the reader open the original themselves; and a find whose licence clears
our bar joins the library when a reader opens it. This changes "A web find is a pasted
link targum found" (2026-10-31) in one place: the reader's build is still theirs, and a
copy of it may now also go on the shelf, naming nobody.

- **The source line.** On home's pick card and on every row of More that fit you, under
  the facts, one muted line: the outlet, and for a dated find its day ("Ynet · 2 Nov";
  "2 нояб." in Russian, the page's own date format). A shelf text is undated ("Project
  Ben-Yehuda"). The outlet is always a name the row already holds: a find's publisher (the
  feed list's, a YouTube channel's, a podcast show's), the site for a live web look that
  stored none, or the outlet a catalogue `credit` names ("…, via Sefaria" says Sefaria).
  Never a name a model wrote. A row targum wrote itself (a dialogue) has no line.
- **The outlet is the link**, underlined in teal with ↗, opening the original in a new tab
  (`rel="noopener noreferrer"`). Read, Watch or Listen stays the press. A shelf text links
  its page where one can be named (its http source, Sefaria's page, YouTube's watch page,
  Ben-Yehuda's `/read/N`, or `licence_url` when that is the text's own page and not a
  licence's terms) and otherwise names the outlet without a link. In More that fit you the
  line sits under the row's own link, never inside it. Under a coarse pointer the link's
  press grows to 44px with no line moved (David: enough for §14). Home is a desk page and
  fetches nothing from the outlet: no favicon, no picture.
- **The bar for joining the library** is a list, not a standing: CC0 or public domain,
  CC BY, CC BY-SA, and their NonCommercial forms (BY-NC, BY-NC-SA). NoDerivatives in any
  combination, all rights reserved, unknown, and terms the list does not name (MIT, or
  free-use wording other than the exact recorded terms below) never join
  (`promote.clears`). NC is in because reading the
  shelf stays free (David). `licensing.verdict` now reads ND before NC, so "CC BY-NC-ND"
  is the refusal it was always meant to be.
- **Attribution-only free use joins too** (David, 2026-11-02, later the same day): "free
  use, attribution required", as `sources.json` records it for the Government of Israel
  and the Knesset, is treated as CC BY, a credit owed and derivatives allowed. It is
  matched on those exact recorded terms (`promote.FREE_USE_WITH_CREDIT`), never on text
  that merely reads like them.
- **The licence is read from the source.** In order: the article page's own licence tag
  (`rel="license"`, a licence `meta`, schema.org `license`) pointing at a Creative Commons
  licence or the CC0/public-domain deeds; YouTube's `status.license`; and, where the page
  carries no tag, the licence the outlet states for its whole site as `sources.json`
  records it for that publisher (David: it counts). A licence that came from the
  site-wide statement says so in the entry (`licence_from: "publisher"`) and links that
  statement. Nothing a model read and no footer text counts.
- **What joins.** When a reader's build of a find finishes and its licence clears, the
  finished folder is copied onto the shared shelf and its reader is rendered again from the
  artifacts with a credit line naming the outlet and linking the original and the
  licence. Nothing is bought: no model, no voice, no fetch beyond reading the page's
  licence tag. Its catalogue entry carries the title, the original's address as `source`,
  the outlet as `credit`, the licence as read, `licence_url`, where the licence came from,
  and the day it was added. One copy per original, keyed on its address; a second reader
  adds nothing.
- **No trace of the reader.** Not the account, the home, the job, nor the time it was
  opened beyond the day added. The shelf's folder is named from the original's address,
  and no proposal row is written for it. A failure here never fails the reader's build.
  This is the shared shelf's second writer after `targum seed`, and it writes only from
  the build queue, never from a request.
- **The back office lists what joined**: title, outlet, licence and day, with a count and
  no reader data. One press takes one down, removing its catalogue entry and its shared
  copy, and keeps its address so it never joins again.
- **A shared copy's reader links two addresses of its own**: its catalogue `source` and its
  `licence_url`, and none beyond the allowlist every reader has. `test_render.py` pins it.
- **No notice change** (David). The copy holds no personal data.

### "from N roots" is a label on the known-words count — 2026-11-02

David, 2026-11-02 (targum-internal#594), choosing between two mocks: under "words known" in
the ledger, rather than a line on the Reading level card. It reads the root lexicon as
"A noun's card names its root and mishkal" (2026-11-02) and counts a root as the family
line does.

- **A label, not a ledger count.** It is a second muted line under "words known", in that
  label's own size and colour, and it adds no figure: no number of its own in the
  reading face, no hue, no tile. The headline stays the number of words (Decision 1,
  2026-10-30); the roots are said about it, never instead of it. It feeds nothing: not
  the ledger's totals, the level ruler, coverage, "How much Hebrew you understand" or any
  yardstick, and nothing calls a reader's roots an achievement (Decision 3, "show, don't
  credit").
- **What it counts.** The distinct roots among the words the reader has marked known,
  each word under the root its family line counts it under (`root_card.family_root`): a
  verb's as the page draws it, with `verb_roots.denied` holding; a noun's or adjective's
  only where the lexicon grades it transparent, so חשבון is not counted under ח־ש־ב. One
  root string with unrelated meanings counts once a meaning (ע־ר־ב evening, guarantee). A
  known word met in no text the reader has finished a section of has no part of speech
  to go on and no root to count; nothing is guessed. The count is exact, never rounded.
- **Live, never stored.** Worked out on each ask from the reader's own word rows and the
  occurrences cache (`occurrences.roots_known`), returned in the story as `roots`. No
  column, no status, no `SCHEMA_VERSION` change, no annotator rename.
- **Where it shows.** Hebrew only; Russian waits for the Russian morpheme card. A machine
  without `roots-he.json` shows no label. Signed out there is no count and no label. It
  stays on the phone's three tiles: at 390 it sits under "words known" without crowding
  the row, as the mock showed.
- The Russian «из {n} корня / корней» is a draft and waits for David's read.

### The Mishkal list beside the Grammar grid — 2026-11-02

David, 2026-11-02, answering the Mishkal grid mock. It amends "What next leads with your
biggest grammar gap" (2026-10-30), which kept the half beside the grid for Topics, and it
reads the same root lexicon as "A noun's card names its root and mishkal" (2026-11-02).

- **A list, one square a row.** A mishkal has no tense, so there is one column. A row is
  the pointed template, its transliteration and what the pattern means, then one square,
  drawn with the grid's own squares: the exact share of the noun and adjective tokens of
  that pattern, in sections the reader finished, whose dictionary form they have marked
  known. Ignored words come out. It is a real table with scoped headers, spoken only, so
  a screen reader says "miktal, Known, 34%".
- **Which patterns.** The 25 on ling-he's reviewed list (`annotate.mishkal`), suffixes
  included (־י, ־ות, ־ייה, ־ית, ־ון, ־אי), each shown only once the reader has met it at
  least once, in the list's fixed order, so a row never moves as the numbers do.
  Templates are spelled in ק־ט־ל, as the lexicon and the card spell them; re-spelt in
  פ־ע־ל, מִקְטָל would be מִפְעָל, a real word in its own list. A pattern is the one the
  card is given (`root_card.hebrew_shape`): none where the annotation gave the noun a root
  of its own, and never a binyan's name.
- **The meanings are ling-he's, reviewed 2026-11-02.** Thirteen of the 25 drafts changed
  (מִקְטָל is "often a place or a thing done", not "a place or a tool"; קָטִיל is
  "-able" only in newer words). One meaning a pattern, said once in the catalogue under
  `reader.card.mishkal.<key>` and read by both the card and this list. Each pattern also
  has a sentence for What next, as each binyan has.
- **The floors are the grid's.** 10 tokens for a figure and "—" under that; 30 to be
  named the gap. The weakest of those with 30 is outlined in teal where it sits under the
  others pooled. A square with a figure opens its words under its own table, as the
  grid's do, and one list is open at a time across the two.
- **What next names one gap.** Whichever of the two candidates sits further under the
  other common patterns of its own kind, in the points the two sentences would say: raw
  shares are not compared, because noun patterns run higher than verb forms. A tie goes
  to the binyan (`gaps.lead`). The headline is "Your biggest gap: מִקְטָל words", then
  "You know 34% of the miktal words you meet, against 68% for the other common
  patterns.", the pattern's sentence and two words of it the reader met. Each list still
  outlines its own weakest. The heading over the grid stays "Grammar".
- **Where it stands: under the grid, at every width** (David, 2026-11-02, choosing
  between the two desk layouts drawn from the built page at 1440, 1280 and 1024). In What
  next's gap block, the list stands under Grammar across the whole column, and the grid
  keeps its 36rem and its long column names. It was built beside the grid from 80rem, in
  the half kept for Topics, with the grid narrowed to 30rem; there the meanings wrapped to
  two or three lines in columns of about 14rem, and a band was still left under Grammar.
  Under the grid every row fits on one line and nothing is left empty. On a phone it
  stacks under Grammar as before. Topics, when it exists, gets a row of its own under
  both.
- **Two columns of rows, not one long one** (David on the mock: "too much space under the
  binyanim chart"). A reader meets 10 to 18 patterns, and one column of them beside a
  seven-row grid left a tall empty band under Grammar. So the list is split into two
  tables of rows in its own order, which stand side by side wherever the block is 26rem
  wide and stack as one list on a phone. At a desk each column is wide enough for the
  meaning on the pattern's own line, and a meaning cut short says itself whole on hover.
  Moving the floor notes, the open word list or What next's two lists into the band was
  weighed and left: those change size with what is open, and the band came back as soon
  as a list was closed. Balancing the list itself holds whatever is open.
- **It feeds nothing.** No pattern is counted into the level ruler, the ledger, "How much
  Hebrew you understand" or any headline count, and nothing says a reader "knows" a
  pattern. A machine without `roots-he.json` draws no list, and What next stands as it
  shipped.
- **Where the data comes from.** Read at count time off the lexicon the card reads, kept
  beside each form in the occurrences cache (`VERSION` 8, rebuilt free). No DICTA run, no
  annotator rename, no `SCHEMA_VERSION` change. Hebrew only.
- The Russian strings («Мишкаль», the transliterations, the meanings with the shipped
  binyan spellings «паал», «хифъиль», «хитпаэль», and the 25 sentences) are drafts and
  wait for David's read.

### Podcast finds are scored on a transcript or two minutes — 2026-11-02

David, 2026-10-31 (targum-internal#621, slice C of the web-discovery plan): podcasts and
radio are found from their transcripts, or from a short sample transcribed on targum's
budget. It adds a source to "A web find is a pasted link targum found" (2026-10-31) and
changes no rail. Behind `TARGUM_FINDS_PODCASTS` until David switches it on.

- **A reviewed list, not a search.** The shows are a list in the code
  (`finds/podcasts.json`), each with its licence and what its robots.txt said when it was
  read: 52 Hebrew shows on 2026-11-02, Kan's programmes first (which is what "radio"
  means here; a live stream is out), then Galei Tzahal, Haaretz, Globes, the sports
  channels and independent shows, picked from Apple's directory for Israel. Each carries
  the chips it is about, so "Topic" finds its episodes at once. The list says what was
  left out and why: Spreaker's download host refuses every crawler, so no Spreaker show
  can be sampled; two shows the feed marks explicit; two dead feeds. A curator adds one by
  editing the list, or as a `kind: podcast` row in sources.json.
- **The month's shows to look at** (2026-11-05, plan §1.3). `targum finds shows` asks
  Apple's directory for Israel once for each topic's Hebrew phrase and lists the
  active Hebrew shows that neither the list nor sources.json holds, with draft rows. It
  is free and read-only. A show joins only when a curator has read its feed, licence
  and robots.txt and written it into the list.
- **Any licence, and the feed's own terms.** Almost every show is all rights reserved.
  A find is the reader's own reading, built from the episode's audio when they press
  Listen, as a pasted link is, and never shelved. targum reads only what a podcast app
  reads (the public feed, and the audio file), direct and never through the paid exit,
  and only where robots.txt allows the feed and the audio host.
- **A transcript first, and it costs nothing.** An SRT or VTT `podcast:transcript` is
  read and scored. One mostly not in Hebrew letters is not the episode's words
  (Buzzsprout's machine transcripts of a Hebrew show came back in English) and gives way
  to a sample.
- **Otherwise two minutes from the middle.** The middle, because a show's first minutes
  are its jingle and its sponsor. Only that stretch is asked for, by byte range, never the
  episode. whisper hears it at $0.006 a minute, about 1.2¢, at most 10 a day and 300 a
  month (about $3.60), inside the same $55 a month as the other sources (it was $30
  until 2026-11-06). When a cap or
  the budget is reached the round says so and stops sampling. The episodes left over are
  not pooled, so one never measured is never offered, and another night may hear them.
  Only a sample whisper heard counts against a cap. A refusal by the transcriber (on the
  box's first run, OpenAI out of credits) stops the sampling and leaves the episodes
  waiting, and a sample whose audio would not come or cut is dropped with its reason
  written on the run (2026-11-02).
- **30 a night and 600 a month** (David, 2026-11-03), up from 10 and 300: at about 1.2¢
  a sample, at most 36¢ a night and $7.20 a month, still inside the same
  `TARGUM_FINDS_BUDGET_USD`, which stops the sampling first if the other sources have
  spent it.
- **The pool keeps counts and a speech rate.** The sound and the words are deleted once
  scored. The row keeps the lemma counts and the words a minute heard (`find.rate`,
  schema 57), for the audio band. Under 30 words a minute is music, and is not offered.
- **The gate costs nothing.** An episode its feed marks explicit, one under three minutes
  or over two hours or of no stated length, and one whose title or summary the screen
  refuses is dropped off the feed alone. The heard words are screened again. Hard news
  stays.
- **The card is a podcast's.** It says Podcast, its minutes and the show's site, its
  press is Listen, and its credits are a credit a minute, which is what Listen will
  quote.
- **Counted into the `podcasts` register as counts**, by "Public finds count into the
  yardsticks, as counts" (2026-11-01). No show-level prior is taken from readers' builds:
  a built episode is a private import.

### A noun's card names its root and mishkal — 2026-11-02

targum-internal#593 and #596, epic #597. This follows ling-he's and ling-ru's sublexical
research (2026-10-30) and David's decisions of that day: the numbers stay in words, a root
family is an extra line, the card shows and never credits, and the roots come from our own
lexicon. David answered the mock on 2026-11-02. It amends "'Met' means a section you
finished" (2026-09-28), whose family line counted a verb's root only.

- **Root, on a noun or adjective.** The card gets the same Root row a verb has, from
  targum's own root lexicon (`annotate.root_card`, agreed rows only). `verb_roots`' deny
  rules hold over every source, so a denied root shows nothing. A verb keeps its own root
  and binyan.
- **The root's meaning after every root** (David, 2026-11-02), on nouns and verbs alike,
  in the soft ink: "כ־ת־ב · write". It is how one root string with two meanings is told
  apart (ע־ר־ב "guarantee" against "evening"). The lexicon's meanings are English, so
  **the Russian interface leaves them off** until a translation is quoted and bought.
- **Mishkal.** The row is labelled as Binyan is, "Mishkal" / «Мишкаль» (David,
  2026-11-02). Its value is a noun's or adjective's pattern as a pointed template
  (מִקְטָל) or a suffix (־ות). About 25 productive patterns add a meaning after it ("often
  a place or a thing done"); any other shows its template alone. The meanings are ling-he's
  reviewed 25 (`annotate/mishkal.py`, "The Mishkal list beside the Grammar grid"), said
  once under `reader.card.mishkal.*` for the card and the list alike.
- **Borrowed, no Hebrew root.** A loanword says this in its Root row. It gets no mishkal
  and no family line.
- **The family line counts nouns.** "N words from this root met, K known" now counts a
  noun or adjective the lexicon grades transparent. חשבון shows ח־ש־ב and is not counted
  under "think". Where one root string has two meanings, the line counts only words with
  the asking word's meaning. It is still never a headline: no count, level or yardstick
  reads it, and a word marked known gives its root no credit.
- **Russian.** The Root row shows the root morph with its meaning (English interface only)
  and its other spellings after "also": "ход · go · also хож, ш". A Prefix row follows,
  with what the prefix adds: "при- · arriving", «при- · прибытие» under the Russian
  interface, and no sense under any other. The same family line is counted by root morph
  over words graded transparent.
- **The Prefix row is said only where the prefix means something** (targum-internal#600,
  2026-11-16). It was drawn on every prefixed word, so понять showed "по-" as if it meant
  something there. Now it shows on a verb the root lexicon grades transparent **and** that
  targum's own list names (`annotate/ru_prefixes.json`, ling-ru): twenty prefixes with one
  or two senses each, and about a hundred verbs, each read in the one sense it carries
  (выйти "out", пойти "start", поговорить "for a while"). Both, because the lexicon grades
  the word and not the prefix: узнать, показать and начинать are graded transparent, and
  "у- · away" or "по- · for a while" on them would teach something false, as "с- · down"
  would on сделать, whose prefix only makes делать's partner. An opaque or partial verb
  (понять, заниматься, выиграть), a noun and a verb off the list have no Prefix row. The
  list grows by ling-ru's reading, verb by verb. A page built before this shows no Prefix
  row until it is built again. The prefixed motion verbs as one grid, and prefix
  practice, wait for a design of their own.
- **A page carries only its own words' rows** (`extensions.shapes`,
  `extensions.morphemes`). The lexicons are private, read from
  `/etc/targum/roots-<language>.json` on the box, and never in the repository or the
  wheel.
- The Russian interface strings («Мишкаль», «Заимствовано, корня в иврите нет», «также
  {spellings}», «Приставка») are drafts and wait for David's read.

### What to read next teaches words that come back — 2026-11-01

targum-internal#614, Phase 2 of the comprehensible-input epic #617, from ling-he's research
of 2026-10-31 (recommendation 3) and David's decisions of the same day: floor 90% of
running words, aim 94–97%, the chooser goes by the estimate, and nothing asks for
feedback. It amends "What to read next is chosen on running words" (2026-10-31), whose
band ordered by nearness to the aim alone.

- **Why.** Words are learned from reading only when they come back: one graded reader
  leaves about one new word in 25 after three months, and none met fewer than eight
  times. So of two texts a reader can read equally well, the better one is the one whose
  new words return.
- **The score** (`learning.py`) is the expected number of such words per hundred running
  words, for one reader and one text. A word adds its chance of being unknown (1 on the
  list at steps 1–3, 1 − the estimate's chance where unmarked, nothing where known),
  times how useful it is, times how often it comes round in the text (nothing for once,
  half for twice, whole from three), times one plus how likely it is to come back. Useful
  means common in everyday Hebrew: its share of the conversation and news yardsticks,
  log-damped, and nothing for a word on neither. It comes back (1) where it is in the
  next three unread texts of the text's collection or the reader met it already in a
  finished section, or (½) where it is a word of the text's own topic or one the reader
  likes. Per hundred words, so a long book is not preferred for being long.
- **Narrow reading.** A text that continues a collection the reader started (the next
  unread part of an ordered one, any unread member of an author's shelf) is worth half as
  much again, and counts as on the reader's interests.
- **The order inside the band**, in `choose.key`: real texts before scenes, as before;
  then **fit**, in steps of a point from the aim, every text inside 94–97% being one step;
  then **learning value**, in steps of a quarter of a word per hundred; then
  **interest** (a topic the reader likes, or continuing what they started); then
  **freshness** (a find's: within a day, within a week; the shelf has none); then exactly
  how near the aim. Fit stays first so that what a text teaches never lifts it past one
  that reads better, only decides between texts that read as well as each other. The
  steps are coarse so each later term gets a say: with exact distances the aim would
  decide everything and the rest would never be read. Under the floor, too easy and
  unmeasured are ordered as before.
- **Medium bands.** Reading with targum's glosses and video keep a floor of 90% and the
  94–97% aim. Audio with no text on screen has a floor of 95% and an aim of 97–99%, as the
  listening research asks. Every reader targum builds shows its text, so nothing on the
  shelf or in the finds is held to the audio band yet; it waits for a surface that plays
  with the text away. "Something light" (98% and up) is named and not offered.
- **Per-text topics.** Each catalogue text has the topics of the topic lexicon its
  running words are about (3% or more of them, shown topics only), worked out once per
  index. The shelf is matched to the topics a reader's reading suggests, as a web find
  already was, and Something else prefers a pick of another kind or collection that is
  also on another topic.
- **What is shown does not change.** The card, the list and More that fit you draw what
  they drew. A suggestion row now carries `learn` and `about`; no page prints them.
  Nothing new is stored and nothing is asked: the score reads the reader's marks,
  look-ups and met words and the library's own counts.
- **Measured, 2026-11-01** (`scripts/eval_learning.py`, offline, no spend), over 274
  Hebrew catalogue texts built on the laptop, 100 simulated readers a row whose true
  vocabulary the estimate does not see. After two texts read, the first pick's new words
  that come round twice or more rose from 0.64 to 0.83 per hundred, the everyday ones from
  0.60 to 0.75, and new words met three or more times over the next two picks from 5.1
  to 5.5 per thousand words read. After eight, 0.49 to 0.81, 0.34 to 0.63 and 2.9 to 3.5.
  Fit held: the pick lands in the band as often or more (34% to 35%, 43% to 46%), its
  mean coverage moved under a point (91.6% to 91.1%, 92.1% to 91.8%), and inside the aim
  it went from 28% to 25% after two texts and from 23% to 25% after eight. Before any
  reading nothing changes, because nothing is in the band to weigh. Weighing every text
  for one pick took a median 14 ms.
- **Not yet:** speech rate for audio, multiword expressions as one unit, and offering a
  text's three to five most recurring words before it (the rest of #614's card).

### Public finds count into the yardsticks, as counts — 2026-11-01

David, 2026-11-01. It amends "YouTube finds are scored on the track somebody wrote" and
"What learners bring is counted in the tables, never kept" (both the same day), and "A
web find is a pasted link targum found" (2026-10-31), whose pool kept its bags out of
the tables until now.

- **Every kept find's lemma counts are folded into `words` each night** by `targum tables
  sweep --store` (`tables.finds`), as public contributions: a YouTube video find into
  `video`, a podcast find into `podcasts`, a news find into `news`. A live search's web
  find is sorted by its host the way what readers bring is (`imports.sort`): news,
  social, video or podcasts, and a host on none of those lists is not counted at all.
- **Counts only, because a find was only ever counts.** The pool never held a find's
  words, so the tables cannot either. A row's unit is `finds:` and a hash of the
  address, its source `finds:<kind>`, its licence "counts only; text never stored", its
  tool the scorer's map (`forms/1`). A bag has no word order, so a find adds to `words`
  and never to `phrases` or `roots`, and its words take the part of speech the shelf
  counts them under most often, so "of" and "the" stay out of a weighting.
- **A find is public web material targum found itself, not a reader's.** It goes
  through a guard of its own (`public_finds` makes the only thing `fold_finds` takes),
  and it never reads a reader's home. What a reader builds from a find with Watch or
  Read is their own import, and reaches the tables only through the imports pool's floor
  of ten readers. So the fold runs whatever `TARGUM_IMPORT_COUNTS` says: it covers no
  reader's material, and the privacy notice has nothing to add for it.
- **One address is counted once.** A find's unit carries the same hash as the nightly
  feed count's unit for the address (2026-11-01, "News is counted from the feeds every
  night"). A find whose item the feeds have counted is passed over, and one counted
  before the feeds reached its item is retired the night they do. The feed's count
  stands, because DICTA read it, phrases and roots too.
- **The counts outlive the find.** A find leaves the pool after a week, thirty days or
  two months. Its count stays, as a news item's stays after it leaves its feed and an
  outside corpus's stays after it is put away. A list measures the language as it was
  written, and nothing of the find's words was kept to take back out.
- **A web find's host is not news for being found.** "A host the finds pool has pooled
  an article from" now means a news find's host, read off a followed feed. A live search
  lands on blogs and shops too, and those would otherwise have filed as news, both here
  and in what readers bring.

### YouTube finds are scored on the track somebody wrote — 2026-11-01

David, 2026-10-31 (targum-internal#620, slice B of the web-discovery plan): targum may
fetch YouTube subtitles nightly through the box's residential proxy, at most 120 videos a
night, keeping hard news and dropping adult and graphic content. It adds a source to "A
web find is a pasted link targum found" (2026-10-31) and changes no rail. Behind
`TARGUM_FINDS_YOUTUBE` until David switches it on.

- **Found by the Data API, one query a chip.** Each of the forty chips' fixed Hebrew
  phrases, and four for easy Hebrew, searched with closed captions, Hebrew, Israel, safe
  search strict and the last thirty days. A night spends at most 3,000 of the project's
  10,000 daily units, so it asks about thirty queries and the next night starts where it
  stopped. A video carries the chip that found it, so "Topic" finds it at once.
- **And the channels a curator chose** (2026-11-05, plan §1.2). Before the searches,
  each night reads the newest uploads of every seed channel: a `kind: video` publisher
  in sources.json whose homepage is a YouTube channel's address. Three units a channel,
  the last thirty days only, and the same gate, track, cap and budget as a search's
  videos. The list is the curator's and starts empty; nothing else changes.
- **Only a track somebody wrote.** The plan let an auto-caption track score too, flagged.
  This slice takes only Hebrew tracks a person wrote: a find is offered on its words, and
  YouTube's guess is not words anybody checked. A video whose only track is YouTube's own
  is dropped, by the Data API's word before anything is fetched, or by yt-dlp's.
- **Any licence.** A find is the reader's own reading, built when they press Watch as a
  pasted link is, and never shelved.
- **The gate comes before the proxy.** An age-restricted video, one not public, not
  embeddable, live, blocked in Israel, under a minute or over thirty, said to be in
  another language, or whose title or description the screen refuses, is dropped off the
  Data API's answer, which costs nothing. The track's own words are screened again, and
  yt-dlp's age limit of 18 drops a video too. Hard news stays.
- **Only the track crosses the proxy**, never a picture or a sound, and the track is
  read, scored and deleted: the pool keeps the counts. Each run is counted at about
  1.5 MB at $1 a gigabyte and written on the round as it goes, inside the same monthly
  budget as the other sources (`TARGUM_FINDS_BUDGET_USD`).
- **The card is a video's.** It says Video, its minutes and the site, and its credits are
  a credit a minute, which is what Watch will quote.
- **Counted into the `video` register as counts.** Decided the same day: see "Public
  finds count into the yardsticks, as counts" (2026-11-01).

### Show me something harder — 2026-11-02

David, 2026-11-02. It adds to "Home's one card finds what fits you" (2026-11-01), still
behind `TARGUM_FIND_BUTTON`.

- **Only where nothing fits.** When the card says "We found nothing at your level
  today.", a ghost "Show me something harder" sits beside Topic. Nowhere else: not under
  a pick, not after the day's searches are used up, not once it has found nothing harder.
- **What it offers.** The text nearest above the reader's level: a text under the 90%
  floor, the one whose estimated share of running words known comes closest under it
  first, in whole points, and inside a point one on the topic chosen, or on the reader's
  own topics where none is. With a topic chosen, only texts on it. From the shelf and the
  finds the pool already holds; it never starts a look on the web.
- **The pick says what any pick says.** Its share known ("78% known"), its facts line and
  the usual Read or Watch. No warning and no extra help. Something else on it walks to
  the next nearest miss; with none left the card says "We found nothing harder today."
- **Read next is unchanged.** Nothing under the floor is offered by the card, the finds
  or More that fit you unless this press asks for it (`suggest_next`'s `under`,
  `provider.offered`'s `under`, `finds.button.harder`).
- **The record.** A harder pick is still a suggestion shown, opened, finished or set
  aside, under clause 3.6 as it stands; its rows carry `harder` (schema 56), and nothing
  else changes.

Amended 2026-11-02 (David, the same day): **when nothing fits, the card reads as a next
step, not a dead end.** It says plainly where things stand, and its press says what you
will get: the closest text and how much of it you know. No "today".

- **The sentence.** "No new text is 90% known for you yet.", the figure the floor's own
  (`choose.FLOOR`), never written into the copy.
- **The press.** "Read one at 78% known": the exact share known of the very text the
  press opens first, the nearest miss in the order above, said as that pick says it, and
  with the pick's own verb, "Watch one at 64% known" for a video and "Listen to one at 83%
  known" for a podcast. The figure comes with the empty answer (`nearest`, ranked from the
  press's own body), so it starts no look on the web and spends nothing. With no text
  under the floor there is no press, and the sentence stays.
- **After the last miss.** "No other new text is close yet.", with Topic alone, in place
  of "We found nothing harder today."

Amended 2026-11-03: **a topic matches the shelf by register where its words cannot.** A
chip matches a shelf text through its lexicon topic only where that topic is shown, and
religion is not, so with Religion chosen the press vanished with the whole religious
shelf under the floor. Religion now takes the biblical, rabbinic and medieval texts by
register (`finds.chips`, `Chip.registers`); no other chip has registers.

Amended 2026-11-03 (David, the same day): **a topic with nothing under the floor falls
back to any topic, and says so.** Where the topic chosen has no text under the floor (no
shown topic, no registers, nothing pooled for it, or all of it walked), the press offers
the nearest text on any topic, the reader's own topics first: "Read one at 82% known (any
topic)", with the pick's own verb as above. The pick opens as any pick does. This
replaces "With a topic chosen, only texts on it" where the topic has none.

### Home's one card finds what fits you — 2026-11-01

David, 2026-11-01 (targum-internal#615, approving the integrated mock "One to try next,
v3" the same day). It amends "A web find is a pasted link targum found" (2026-10-31) and
"Home is Your targums, and Continue leads it" (2026-10-08) in the side column only. Behind
`TARGUM_FIND_BUTTON` until David has seen the real build.

- **One card.** The try-next card, the Find card of the first mock and the upload slab
  become one "One to try next" card: the pick, then Read (Watch for a video), Something
  else and Topic ▾, all shared `.btn`s, and under a hairline the page's one filled press,
  Upload. Another, the separate Find card and the upload's three wordings are gone. On a
  phone the card comes straight after Continue.
- **Something else goes on to the web.** It asks the shelf for the next best while the
  shelf has one. After that it asks the pool of finds, and where nothing there fits, it
  looks on the web in the pick's place: three steps as the server reports them, about
  30 seconds, and Stop, which puts the last pick back and stops the look fetching. The
  search is targum's spend, not the reader's: three a reader a day, thirty a box, the
  same query once a day, eight pages a look, inside the discovery budget. "N web searches
  left today" shows only at two or fewer.
- **Topic** opens forty everyday topics, the reader's likely ones first (from the topic
  lexicon over what they finished and saved). A chip picks again at once, and the press
  then names it. There is no free-text box: the query is fixed words, a topic phrase, the
  language and a level.
- **The pick says little.** Its share known, short ("94% known"), its facts line and, only
  where it costs something, its credits. The facts line is the one thing that tells a
  library text from a web find: the kind for one, the site for the other. "Uses none of
  your credits" is no longer said on this card, so a press that costs still says so first
  and a free one says nothing.
- **Comprehensible input is named once**, at the top of How we choose: "We look for
  Hebrew written for native speakers where you already know 90% of the words. You pick up
  the rest from context." The floor is 90% of running words, the chooser's own.
- **After Read on a find** the card says "We're getting it ready." and the reader opens by
  itself when the build is done, through the web find's own press.
- **More that fit you** sits under the card: three to six library texts at the reader's
  level, from the same chooser, each with its share known and its kind, and a tap opens
  it. Fewer than three fit and the row is not drawn.

### The arrival asks which words you know — 2026-11-01

David, 2026-11-01 (targum-internal#613, approving the mock of 2026-10-31): the cold-start
check that "The chooser estimates the words you have not marked" (below) left for later.
It amends "The arrival is three plain questions" (2026-10-09) in two respects: the count
of steps, and Skip.

- **Where.** After the level, for a Hebrew reader only: two screens, counted with the
  rest ("4 of 5", "5 of 5"), then "Thanks." with no count over it and no way back. Every
  other language still ends on the level ("1 of 3"), and the count changes with the
  language pressed. *(French and Russian too since 2026-11-05: "The words check in French
  and Russian", above.)* **Not sure leads into the check** (David, 2026-11-01, the same day):
  in Hebrew the level screen's way past says "I'm not sure, help me find my level", keeps
  no level, and goes to round one, so the reader the check helps most is the one who
  meets it. Every other language has no check, so there it still says "I'm not sure, show
  me a page" and opens one.
- **What.** "Which of these words do you know?" Round one is 18 real words, three from
  each of six frequency bands (from about the 50th place in wordfreq's Hebrew list to
  about the 19,000th), and 4 made-up words. Round two is 15 more from three bands: the one
  where round one's yeses ran out (the last with at least two of its three ticked) and one
  each side. It has 4 more made-up words. The words are tappable pills, filled in the
  primary when tapped, in one fixed mixed order, unpointed. There is no score, no level
  and nothing said back. Next, Done, the thanks, then Continue opens the first text.
- **Skip is back, on these two screens only** (it went with the old flow on 2026-10-09).
  It goes straight home, past the thanks. It keeps the level said, and nothing of the
  check, not even round one's ticks.
- **A tick is evidence only.** It never puts a word on the reader's list. In
  `estimate.py` a tick says known, and a word shown and left says not known. The share
  of made-up words ticked, pulled towards 15% by two words' worth, is this reader's guess
  rate. It is read into every tick, their claim-grid ticks included. The first text is
  picked by the rung the estimate stands nearest after the check, which `/account/check`
  answers, rather than by the rung said. No page prints it. *(Since 2026-11-04 Your
  Progress does, labelled, until the marks reach a rung: "Your level comes from your words
  check until your marks reach one", above.)*
- **What is kept** is the ticked words and when, one row a reader (`checked`, schema 55),
  with the lists' version. They are words marked by the reader, which privacy notice
  clause 3.2 already covers. The words left are never kept. Round one is fixed and round
  two follows from round one's ticks, so what was shown is worked out again
  (`check.shown`). A check taken against lists that have since changed says nothing.
  The row is exported, wiped with a test account and deleted with the account. This
  amends "Nothing new is stored" in "The chooser estimates…" by this one table. Clause
  3.2 names it outright since the same day, in David's words: "the words the Data
  Subject marked as known on the check offered on arrival, with the date, which are used
  only to estimate which texts suit them".
- **The words are fixed, not drawn.** `check.py` holds 48 real words and 16 made-up
  ones. ling-he vetted the made-up words (2026-11-01, `tests/test_check.py` holds the
  checks). None is in wordfreq's 592,000 Hebrew forms, the 104,000 verb forms or the
  Tanakh. None is a word once a ו or י is restored (מרגזת is מרוגזת written short) or a
  prefix letter or ending is dropped. None is one letter from a common word a reader
  would take it for. None has the shape מ + root + ת, the feminine participle written
  short, which is how מסגפת, a real word, got through an earlier list. Each is a real
  noun pattern on a real root (taCCuCa as in תחבורה, taCCoCet as in תלבושת). Four real
  words of the same shape (תמיד, תקופה, תחבורה, תערוכה) keep a ת at the start from
  giving the made-up ones away. Changing a list means a new `check.VERSION`.
- **By keyboard and screen reader**, each word is a toggle button with `aria-pressed`,
  in a list named by the question, in Hebrew and right to left. Focus lands on the first
  word of each round and on the thanks. Every press reaches 44px.

### The chooser estimates the words you have not marked — 2026-11-01

David, 2026-10-31 (targum-internal#613, Phase 1 of the comprehensible-input epic #617):
the chooser may use an estimate of what a reader knows, pages keep showing marked-only
figures, and nothing asks the reader for feedback. It amends "What to read next is chosen
on running words" (2026-10-31), whose share was marks only.

- **One number per reader.** `estimate.py` gives each word a difficulty, the log of its
  place in the language's frequency list, and each reader a `theta` on the same scale:
  roughly where in the list they know half the words. The chance they know a word they
  have not marked is σ(0.8 × (theta − difficulty)), a one-parameter Rasch model. It
  says nothing about part of speech, loanwords or root families yet. *(A borrowed word
  since 2026-11-05: "A borrowed word is easier than its frequency says", above.)*
- **What theta is fitted on.** A word marked known says known. A word at steps 1–3 says
  not known. A word looked up and not since marked known says not known, once. A word met
  in a finished section and neither looked up nor marked says probably known, at a tenth
  of a mark's weight. A word ticked on "Words you may already know" says known, but is
  read as from a reader who also ticks 15% of the words they do not know, because a tick
  costs nothing. The rung named on arrival is the starting guess, then the rung the marks
  reach, then aleph. It is fitted again whenever the list, the look-ups or the meetings
  change, which is after a sync, and kept in memory between. Nothing new is stored.
  *(One table since 2026-11-01, the words check's ticks: "The arrival asks which words
  you know".)*
- **A mark always wins.** Known is 1, a word being learned is 0, an ignored word is out
  of the total. Only an unmarked word gets a chance.
- **What goes by it.** Home's card and Something else, Your Progress's "Texts at your
  level now", and whether a web find is offered all rank on the estimated share of a
  text's running words. `choose`'s floor, aim and ceiling are unchanged. A Hebrew
  beginner's card yields to a real text whose estimated share is in the band.
- **What is shown does not change.** *(Reversed on 2026-11-04: "A text's figure is our
  estimate until your marks settle it", above.)* The card's line, the list's figure and a find's
  figure still say the share the reader marked ("Known means marked"). A reader who marks
  little can be offered a text as at their level that says "You know 40% of the words
  here". The suggestion record (clause 3.6, "the share of its words the Service estimated
  the Data Subject to know") now carries the estimate.
- **Whose data.** Only the reader's own: their list, the words they met (kept with the
  list) and their look-ups (the record of use, so none where the box keeps no record or
  the reader switched it off). It is used only to choose what to suggest to them, the
  purpose clause 3.6 names. Nothing is pooled across readers yet (#586).
- **Measured, 2026-11-01** (`scripts/eval_estimate.py`, offline, no spend). Held out on
  the laptop's own marks: pooled AUC 0.92, Brier 0.057 against 0.078 for the base rate,
  calibration error 0.03. On simulated readers over 434 Hebrew texts, an unread text's
  coverage is predicted within 4–5 points, where marks alone are 36–78 points off. Before
  any reading the first pick lands in the band for about half of readers, against 1% on
  marks. After reading, the estimate runs 3–4 points high and picks as well as marks do.
- **Not yet:** pooled difficulty (#586) and forgetting. *(The cold-start check was built
  on 2026-11-01: "The arrival asks which words you know", above.)*

### The Library's bands count running words — 2026-11-01

targum-internal#613, as the comprehensible-input plan set out: the Library, Your Progress
and Home say one number. It amends "The Library is shelved by how much you'd follow"
(2026-10-09) and closes the gap "What to read next is chosen on running words"
(2026-10-31) left open.

- **Every share of a text a page shows counts running words**, marks only: the Library's
  figures and shelves, a Home shelf row's "You know N% of the whole text", a playlist's
  figure and the conversation's shelf list. A catalogue text is counted from the lemma
  index, and a built text from its own annotation's counts, kept beside its forms in
  `lemmas.json`. Names, numbers, one-letter clitics and ignored words are out, as the
  chooser counts.
- **Read it now is 90% and up, A stretch 80–90%, Hard for now under 80%.** 90% is the
  chooser's floor. The stretch used to start at 75% of distinct forms. 75% of running words
  is one new word in four, and reading with help stops working at about 80%. The 80 is
  the builder's proposal, for David to confirm.
- **Your Progress's ladder counts readable texts the same way**, so a row still opens a
  shelf holding exactly the texts it counted.
- **The shelf is roomier.** A distinct-form 90% was about 95% of running words. In
  ling-he's simulation a gimel reader went from 8 to 105 of 191 modern texts.
- **The reader's own bar is unchanged.** "N of M known" counts the words on the page.

### News is counted from the feeds every night, and its first list lands when it is ready — 2026-11-01

David, 2026-10-30 (the language tables' question 1) and 2026-11-01 (targum-internal#582).
The picker under "How much Hebrew you understand" offered conversation, literature and the
Bible only: news held about 1,900 counted words on the box, under the yardstick's 50,000
floor, and news is meant to be the default.

- **The box counts what the feeds carry, at 01:30 UTC each night.** An item's words are
  the feed's own full text where the feed carries one, and otherwise its title and
  summary. No page is fetched. The round runs inside the service (`tables.news`,
  started by `serve.start`), reading the items the server already keeps warm for
  `search_sources`, so it adds no pull of its own. It reads them with the service's own
  DICTA, one item per call, waiting its turn on the model's lock, so no second copy of the
  model is ever loaded (memory: box OOM was DICTA batching). That is why it is not in the
  `targum-tables` unit, which refuses to load a model at all. The round logs the
  process's memory before and after, with its high-water mark, in the journal's
  `tables: news` line.
- **Only counts are kept.** Each item is its own unit, a hash of its address, so an item is
  counted once, however many nights it stays in a feed and however many of one outlet's
  feeds carry it. Its source is the outlet (`feed:<key>`) and its licence is the outlet's
  own, or "all rights reserved", followed by "counts only; the text is never stored". No
  title reaches a log. Only the Hebrew news feeds `sources.json` lists are read. A reader's
  import, a subscription and a chat turn never reach this count. The web finds' own word
  bags are folded beside it, never twice for one address: see "Public finds count into
  the yardsticks, as counts" (2026-11-01).
- **A night's cap is 20,000 words or 400 items, not 40 items.** "Up to ~40 articles" was
  sized on whole articles. Nearly every feed item is a headline and a summary, about
  sixty words, so forty items would have been 2,500 words a night, three weeks from the
  floor. 20,000 words is about forty articles' worth. On 2026-11-01 the feeds held 479
  items and 30,000 words, so a night reads at most two thirds of what is there. Outlets
  take turns, newest first, so one busy feed, or the one feed that carries whole
  articles, cannot take the whole night. Headlines are a clipped register. The list
  carries them until full-text feeds outnumber them.
- **News gets its first list on the night it crosses the floor, not at the month's
  turn.** `tables snapshot` already writes a register's first list as soon as it holds
  50,000 counted content words, and this keeps that behaviour on purpose. The floor is
  what keeps a list from resting on a handful of texts, and by then news rests on more
  than a thousand items from seventeen outlets. Waiting for 1 December would leave the
  default yardstick missing for a month for no gain. After the first list, news keeps
  the monthly rule like every other register, so its v2 lands when December begins.

### What learners bring is counted in the tables, never kept — 2026-11-01

David, 2026-11-01, toward "build a moat around language learning data". It reverses the
yardstick entry's "A reader's private import is never counted until David decides
otherwise" (2026-10-30), and sits in the "aggregate facts" layer that "private imports
never train" (2026-09-03) left open: a lemma and a count, never a sentence.

- **Everything a reader brings is pooled** into the language tables: links pasted, files
  uploaded, pages photographed and read, a channel subscribed to. Every table a fold
  writes is written (`words`, `phrases`, `roots`, and the readings of a spelling when that
  table lands). What a model wrote is left out though it sits in a home: a rewrite, a
  chat's speech, a scene, the weekly.
- **Each text is sorted by its source** (David, 2026-11-01, the same day;
  `tables.imports.sort`), from what is already written beside it: the source's address
  and the ingester that read it. Nothing new is stored to sort it.

  | the text | register |
  |---|---|
  | a link on a news publisher's domain: a `news` publisher in `sources.json`, or a host the finds pool has pooled a news article from (a live search's web find does not make its host news) | news |
  | an Instagram, TikTok or Facebook post or reel, or a post on X | social |
  | YouTube and the other video hosts in `video.hosts` | video |
  | a podcast's page (Apple Podcasts, Spotify and the like), or an episode read from its audio | podcasts |
  | a photo, or an uploaded document (PDF, Word, text): signs, menus, forms, letters, messages | everyday |
  | anything else, or anything in doubt: a book uploaded, an audio file, a page on no list | imports, "What learners bring" |

  Conversation stays film and TV subtitles, and literature and the Bible stay pure: no
  import is sorted into them. Each register's import counts are filed apart from its
  public counts, as `imports:<register>` (`registers.pooled`), so the pool deletes them
  all together and a list can say how much of it readers brought.
- **A row needs ten readers, in its register.** A word, a phrase or a root in a part of
  speech is written only once the material of at least ten distinct readers holds it in
  that register. One reader with a
  hundred texts is one reader, and a text two readers brought is counted once with both
  behind it.
- **The switch is the reader's**, on the account page, on by default: "Counting the words
  you bring". Off is out of the pool by the next morning. There is no Erase beside it,
  because nothing in the pool was ever the reader's alone. Operators, admins, test
  accounts and anybody leaving are never read.
- **Nothing in the pool leads back to a reader.** The corpus ledger already holds every
  private text's home (`text_homes`) and its tokens, so a count filed by document, by
  any hash of one, or as one text's bag of lemmas could be matched to its reader. The
  pool is therefore made again from nothing every night by `targum tables sweep
  --store`. It reads each counted reader's home in memory, one reader at a time, and the
  only thing it writes is the floor's verdict: one contribution a table, unit
  `imports:pool`, with no reader, no count of readers, no document and no text. Last
  night's pool is deleted rather than superseded, with SQLite told to overwrite the
  pages (`Store.replace_pool`), because two nights side by side would show what one
  reader who stopped had brought. The pool is never pushed or imported.
- **Nothing under the floor reaches a model.** A key under ten readers is never written
  or returned, so a consumer that sends lemmas to a model, such as the topic tagger,
  can only ever be sent what passed.
- **Behind a switch until the notice says it** (`TARGUM_IMPORT_COUNTS`), as the record
  of use was: publishing clause 3.7's sentence and turning this on are one decision.
  With the switch off the pool is deleted.

**How the yardsticks use it** (David, 2026-11-01):

- **Four modern registers get yardsticks of their own**: social media, online video,
  podcasts and radio, and everyday life, beside conversation, news, literature and the
  Bible, with "What learners bring" last. Each is made of what readers brought of it, with
  any public counts of the register added (`yardstick.SUMMED`). Each appears in the
  picker by the yardsticks' own rule, once it holds 50,000 counted content words, and
  until then it is absent, never 0%. The picker shows every one that has a list.
- **News takes in the news readers brought past 200,000 words.** Below that the news
  list is its own sources alone, and its digest does not move. From `BLEND_FLOOR` up,
  each lemma's weight is its rate in news and its rate in the news readers brought,
  mixed by the brought share of the two, never more than half (`BLEND_CAP`,
  `yardstick.blend_share`). News must still reach 50,000 words on its own feeds. The list
  records the share and size under `blend`, with the pool's provenance beside its own.
  Like every list it changes only when the month turns.
- **Public finds count too**, as public counts beside these: see "Public finds count into
  the yardsticks, as counts" (2026-11-01).
- **A reader who turns counting off leaves the pool that night but leaves a list at the
  month's turn**, since a list is a frozen snapshot (2026-10-30, question 4). The list
  holds shares of the commonest words, which were already ten readers deep, and the
  notice promises that no count is made from their material after they ask.
- **The nightly backup holds each night's pool**, as it holds every table. Two backups
  side by side show how the pool changed in a day. They say whose material changed it
  only to somebody who already knows who stopped that day, and the backups are ours
  alone.

### Television is a yardstick of its own — 2026-12-29

David, 2026-12-29. It adds a register to "What learners bring is counted in the tables,
never kept" (2026-11-01) and a source to "Public finds count into the yardsticks, as
counts" (2026-11-01), and changes no rail.

- **"Television" is a list in the picker**, after "Online video": Israel's TV news and
  series. It shows by the yardsticks' own rule, once it holds 50,000 counted content
  words, and is absent until then, never 0%.
- **It is the broadcasters' own YouTube channels**: Kan 11, Kan News, N12, Keshet 12,
  Reshet 13, i24NEWS in Hebrew and Channel 14 (`registers.BROADCASTERS`, by the title
  YouTube gives each). Kan Educational is left out, since children's television is a
  register of its own. Each is a seed channel in sources.json, so the nightly YouTube
  round reads its newest uploads under the same gate, track, cap and budget as any seed.
- **A find from one of them counts as television**, and so does a video a reader brings
  from one, by the channel its `from.json` names. The same counts-only rules hold: no
  text is kept, and what readers bring passes the floor of ten readers.
- **Online video keeps them too** (`yardstick.ALSO`). A broadcaster's video is still
  online video, so that list takes television's counts in and did not shrink when
  television got a list of its own. A find counted as online video before this day is
  moved to television once (`finds/2`).
- **Not credited on /credits**, as online video is not: these are public finds and
  readers' material, counted and never kept.

### The word counts are credited on /credits — 2026-11-01

David, 2026-11-01 (targum-internal#580, #581). It adds to "A word is said by a person
where one recorded it" (2026-10-31), which made `/credits`, and follows LICENSING.md's
"The yardsticks' outside corpora, counted and never kept" (2026-10-31).

- **`/credits` has a second section, "Word counts"**, under "Words said by people". It
  says what the sources are for: measuring how much of everyday conversation, classic
  literature or the Bible a reader understands (the yardsticks of "How much Hebrew you
  understand", 2026-10-30). It says that only the counts are kept, never the text.
- **One row for each source, ruled like a speaker's row.** Conversation is OPUS
  OpenSubtitles, with the citation the corpus asks for (Lison and Tiedemann, 2016,
  LREC 2016) and a link to opensubtitles.org. Classic literature is Project Ben-Yehuda,
  crediting "Project Ben-Yehuda volunteers" and linking benyehuda.org, as they ask. The
  Bible is the Open Scriptures Hebrew Bible Project's morphology under CC BY 4.0, over
  the Westminster Leningrad Codex in the public domain.
- **News is not listed.** It is counted from our own news feeds, and none of its text
  is kept.
- **The changes log still names no source.** `/about`'s rule (`about.UNSAID`, "where a
  text comes from") is unchanged: credits live on `/credits`, and the log says what
  changed.

### What became of a suggestion is recorded, and the estimate is checked against it — 2026-11-01

David approved the notice's words on 2026-11-01 (targum-internal#612, Phase 0 of the
comprehensible-input epic), and the code followed them. Clause 3.6 now names, for each
text, recording or page targum suggests, whether it was shown, opened, finished or set
aside for another, and the share of its words targum estimated the reader to know, with
choosing what to suggest as a purpose. Clause 3.7 adds a pooled count. The notice's date
moved to 1 November 2026.

- **Home's card says what became of it.** `home.js` notes `shown` when the card is drawn
  (once a visit per text), `aside` when Something else sets it aside, and `opened` on
  Open. A text opened from the card is remembered in this browser until it is finished
  there (a catalogue text by its id, a find by the folder its build made), and `finished`
  is said then, once. Each `suggest` row carries its origin (`shelf` or `find`), a find's
  pool id and the share of the text's running words the chooser estimated, or nothing
  where there was none. It names no segment and no amount.
- **A finished section carries its estimate.** The reader takes the share of the
  section's running words the reader knows, by marks, with ignored words and names out,
  the first time it is drawn after the section is first opened, and keeps it beside the
  foot's figures. The `section` row says it, with the distinct words looked up in it.
  A section opened before this says neither.
- **Both are the record of use.** They go through `/events` like every other row: kept
  only where the box keeps the record and the reader has it on, and taken by Erase.
  The account page says each in a plain line of its own.
- **The back office checks the estimate** (clause 3.7): words looked up per hundred read
  in finished sections against the words per hundred the estimate said were new, banded
  by the estimate at `choose`'s floor, aim and ceiling. It is pooled across readers,
  names none and leaves staff out. It counts only the shared library's texts whose
  licence lets them be redistributed, so no upload is in it. A band of fewer than ten
  readers shows nothing but that it has fewer than ten.
- **Not yet:** Your Progress's "Texts at your level" is not recorded. It is a list the
  reader reads down, not a card with one pick, and it waits for a reason to record it.

### A web find is a pasted link targum found — 2026-10-31

David, 2026-10-31 (targum-internal#617, slice 1 #619), on the web-discovery plan
(`docs/web-discovery-2026-10-31.md` in targum-internal). It adds a second source to "What
to read next is chosen on running words" (2026-10-31) and changes no rail.

- **A find is a link, not a text.** targum reads the news it already follows, scores each
  new article's words against a map of the shelf's own lemmas and lets the words go. The
  shared pool keeps the link, its title, host and date, and a count of each lemma, for a
  week. It keeps no text and names no reader. It never enters the shelf, the language
  tables or the map: those are built from public texts through `tables.public_text`.
- **The press is the reader's, and the card states its credits.** Home's card shows a
  find with its host, its length, the exact share of its running words the reader knows
  and what opening it uses: "Uses none of your credits" for an article, since reading
  text is included. Open prices the link as Add prices a pasted one. Where the price is
  what the card said, the tap is the press and it goes through `Library.press` and
  `Library.claim`, like every build. Where it costs more, or the site will not give it
  to us, nothing is built and Add opens with the link, for the ordinary confirm.
- **It builds as the reader's own import**: their job, in their home, never on the shelf.
  "Private imports never train" holds unchanged.
- **Only a find that can be trusted reaches the card.** The scorer is about two points
  either way, so a find is offered only from 1.5 points above the floor. One with more
  than 8% of its words unplaced is not measured, and one that costs more credits than the
  reader has left is not offered, because a one-tap card cannot be a dead end.
- **Finding is free to the reader** and is targum's own spend, held to a budget of $55
  a month (`TARGUM_FINDS_BUDGET_USD`; David, 2026-11-06, up from $30). It is not a job row and never touches the
  reader's rails, so the one-counter rule is untouched. News costs nothing today: a page
  goes through the residential proxy only after a direct knock was refused, and only
  while the budget lasts.
- **Adult and graphic content is dropped; hard news stays** (decision 3). A host list
  and a short list of explicit and graphic terms, in Hebrew, Russian and English, are
  checked against the title and the first 500 words. War, crime and politics are not on
  it. The discovery fetch honours robots.txt, which a reader's own paste does not need
  to.
- **Hebrew only, for now.** The Russian map measured 4–8.5 points off DICTA and waits for
  a map of its own. YouTube (#620), podcasts (#621) and the open web (#622) are slices
  of their own.
- **Not yet:** recording that a find was shown, opened or set aside. That rides the
  recommendation events, which wait on clause 3.6's wording, amended to "each text,
  recording or page the Service suggests".

### What to read next is chosen on running words — 2026-10-31

David, 2026-10-31 (targum-internal#617, Phase 0 #612), from ling-he's comprehensible-input
research of the same day. It amends "A Hebrew beginner's one card is their next scene"
(2026-10-27) and changes how "Texts at your level now" in "Your Progress is a story in
three parts" (2026-10-09) chooses.

- **Coverage is running words.** A text's share is the share of its running words the
  reader has marked known: each word weighs as often as it comes round. Names, numbers
  and one-letter clitics are left out, as are the words the reader ignored. The research
  states every threshold in running words, and on 191 modern texts the two kinds of count
  were 8–26 points apart: the old distinct-form 90% was really about 95% of running words.
- **One chooser, one band.** Home's card and Your Progress's list both sort with
  `choose.key`. A text fits from 90% of its running words. Inside the band, the nearest
  to 94–97% comes first. A text at 99.5% or more never comes before one in the band,
  because it teaches nothing new. Before this change the two chose in opposite
  directions: the list nearest the line, the card the most known.
- **Real before scenes.** Where a real text and a scene both fit, the real text comes
  first. A Hebrew beginner's card is still their next scene, unless a real text is in
  their band, in which case that text is the card. The scenes are beginner supply until
  real easy content fills the gap.
- **When nothing fits,** Home offers the nearest text under the floor, then the gentlest
  unmeasured one, so a reader who has marked little still gets a card. Your Progress
  lists only what fits.
- **Something else** sits beside Open it on the card. It offers the next best text,
  choosing one of another kind or collection over the same kind when both rank equally,
  and never a worse fit for the sake of variety. It asks no reason, and the end of a text
  asks nothing either. The engine learns from what readers do. Per-text topics come later
  (#614). *(Since 2026-11-01 fit leads inside the band in steps of a point, then what a
  text teaches, and Something else changes topic too: "What to read next teaches words
  that come back", above.)*
- **What is shown.** The card's line and the list's figure give the running share that
  chose the text, still from marks only ("Known means marked"). The Library's bands still
  count distinct forms until they move with Phase 1 (#613), so for a while one text can
  read higher on Home than in the Library. Each suggestion logs both shares side by side,
  with the text but no reader. *(Since 2026-11-01 the chooser goes by an estimate and the
  Library counts running words: "The chooser estimates the words you have not marked" and
  "The Library's bands count running words", above.)*
- **Candidates come from a list of sources** (`CANDIDATE_SOURCES`): today only the shelf,
  and later the fresh finds (#619), scored the same way. Each row says its `origin`,
  shelf or find, so a recommendation's record can carry it.
- **Not yet:** recording when a suggestion is shown, opened, finished or set aside, and
  the back office's lookups against predicted unknowns. Each needs a sentence in the
  notice (clauses 3.6 and 3.7) that David has not yet approved.

### A word is said by a person where one recorded it — 2026-10-31

David, 2026-10-31 (targum-internal#610), from the easy-audio research of the same day. It
amends "A word said from its card is on targum" (2026-10-07) and "Your Words says each
word, as its card does" (2026-10-21): the press and the rails stay, and only the voice
changes where a person recorded the word.

- **Where Lingua Libre has the word, a person says it.** People record single words for
  Lingua Libre and share them on Wikimedia Commons. Hebrew has about 3,500 such files,
  pointed and named by the word. `/say-word` answers with that file where one matches,
  and with the voice everywhere else, as before.
- **Matched by the word as written.** The exact pointed form comes first, without
  cantillation or meteg. A bare word, as modern text is written, takes the file only
  when one recorded word has those letters: ספר is סֵפֶר and סַפָּר, so the voice says
  it. A pointed word that matches no file is not tried bare, because its vowels say
  which word it is.
- **CC0 and CC BY-SA only, read per file** off each file's own Commons page, never
  assumed from the speaker. Anything else is left out. Where two people said a word,
  CC0 comes first, then the speaker with more words, so a card's words keep one voice
  where they can.
- **A reader fetches nothing from Commons** ("A reader fetches nothing from any other
  site", 2026-10-30). The files are copied once on the laptop, into the cache beside the
  voice's own clips, and shipped to the box. They are answered the way a clip is. A
  manifest line with no file on disk is not offered.
- **The credit sits under Hear and on `/credits`.** A card that plays a person says
  "Said by YaronSh · CC0" under the button in ink-soft, linked to `/credits`. On Your
  Words the button's title says it. `/credits` is open to strangers and lists every
  speaker with their licence and each word, linked to its file on Commons. CC BY-SA
  asks for attribution on the file itself, and CC0 gets it as thanks. The files are
  Commons' own MP3 copies, and a BY-SA file stays BY-SA.
- **A person's word is free.** No claim and no job: it costs targum nothing to play.
- **Not yet:** the Anki deck still carries the voice's clips. A recording in a deck
  would need its credit carried in the deck, and that waits for a reader to ask. *(A
  reader asked. Amended 2026-11-14: Send to Anki carries a line's recording with its
  credit, where its licence lets it leave; see "Send to Anki talks to the Anki on your own
  computer".)* CC BY recordings (44 files) wait for the bar to be widened, because
  this card's bar is CC0
  and BY-SA.

### How hard a word is, counted across readers — 2026-10-30

David, 2026-10-30. Lookups, marks-known and skips are pooled per word and level with
no reader in the row, and a number is used only once ten readers stand behind it.
Nothing on a page says a word is hard "because readers found it so", and no count of
readers is ever shown. Where pooled difficulty and frequency disagree, the band a
reader sees may move by one step, and it never moves on fewer than ten readers.

- **Ten, not twenty** (David, 2026-10-30): the floor is ten distinct readers per word
  and level, the privacy notice's "at least ten Data Subjects" (`tables.difficulty.FLOOR`).
- **A skip** is a word in a section the reader marked finished that they neither looked
  up nor marked known.
- **The level is the one we gave the reader at the time**, replayed from when each of
  their known words became known; the rung they named on arrival stands in while
  nothing is measured, as it does on the card.
- **Made afresh each night, and only that night is kept**: last night's pool is deleted,
  not superseded, so a reader who erases their record, turns it off or leaves is out of
  it by morning. Every count hangs off the record of use, marks known included.
- **Public, redistributable texts only**, never a reader's home or a private import, and
  never the operator's own accounts.
- **Not before the notice.** The nightly job reads the privacy notice the service serves
  and refuses, deleting any pool, unless clause 3.7 carries its sentence (targum-internal
  #586). Nothing reads the table yet; the band step waits for a card of its own.

### What next leads with your biggest grammar gap — 2026-10-30

David, 2026-10-30 (targum-internal#604, board 4B). It amends "3 · What next" in "Your
Progress is a story in three parts" (2026-10-09). The two lists under it, "Words you keep
meeting and don't know yet" and "Texts at your level now", stay as they were.

- **The headline names one verb pattern**: "Your biggest gap: הִתְפַּעֵל verbs", the
  binyan pointed, then one sentence, "You know 31% of the hitpa'el forms you meet,
  against 80% for the other common patterns." The other common patterns are the other
  binyanim with enough forms, pooled. After it, a short gloss of what the pattern does
  (written once per binyan, in the catalogue) and two words of that pattern the reader
  has met, from their own reading. A word on their list carries its meaning; one that is
  not is shown bare. Nothing is invented: with no word met, no examples.
- **The Grammar grid.** Rows are the seven binyanim, pointed, with the transliteration
  beside them. Columns are Past, Present, Future, Imperative and Infinitive. A square is
  the share of the verb tokens of that binyan and tense, in sections the reader finished
  (met as `occurrences.met` means it), whose dictionary form they have marked known. A
  word set aside as ignored comes out of the count, as it does from a text's share. The
  exact percentage is in the square, by "How much of a text you know is an exact
  percentage". The fill is leaf mixed into the card in proportion to the share, from 8%
  of leaf at nothing to 60% at all of it, so ink text reads on every square (7:1 at the
  darkest); the board's paper text on the darker squares fell under 4.5:1. A participle
  with no tense counts as Present.
- **The floor is 10 forms a square and 30 a pattern.** A square with fewer than 10 verb
  tokens shows "—", and the note under the grid says so. A pattern needs 30 tokens across
  its row to be named the gap. The gap is the pattern with the lowest share among those,
  and its row is outlined in teal. With one such pattern there is nothing to set it
  against, so the headline and the outline are left out and the grid stays. With none,
  the headline and the grid are both left out and the two lists stand alone, under the
  old title.
- **A square opens its words.** Each square with a figure is a button. Pressing it opens
  one plain list under the grid, the words of that square, most met first, each saying
  whether it is known. It is a real table with scoped headers, so a screen reader says
  "hitpa'el, Past, 38%".
- **Topics has a slot and nothing in it.** A row of its own under Grammar (since "The
  Mishkal list beside the Grammar grid", 2026-11-02, which took the column beside the
  grid) is kept for "Topics" and stays hidden until topic tagging exists, which is a card
  of its own. No topic figure is drawn from anything else in the meantime. Filled on
  2026-11-11: "Topics in What next are weighed by how common a word is".
- **Where the data comes from.** A modern verb token in `annotation.json` already
  carries its tense in `feats` (`Tense`, and `VerbForm` for the infinitive and the
  participle). Its binyan is the annotation's where it named one, but since the DICTA
  swap that is only pa'al and hitpa'el (`dicta._binyan_of` reads the two shapes that
  cannot be anything else). Elsewhere it is the CC0 paradigm table's, taken only where
  every verb the table finds for the lemma is in the same binyan, the rule
  `verb_roots.filled` keeps for roots (`gaps.filled_binyan`). Measured on the laptop's
  165 Hebrew texts of one shelf on 2026-10-30: of 36,775 verb tokens with a tense, the
  annotation names a binyan for 14,160, the table fills 14,606 more, and 8,009 stay
  uncounted; where both answer they agree on 98%. The Tanakh's tokens carry no tense
  and are not counted. The occurrences cache keeps each form beside its places
  (`VERSION` 4, and a change to the fill is a new version), read off the annotation for
  free. Nothing is run through DICTA, the annotator keeps its name, and
  `SCHEMA_VERSION` is untouched. A verb with no binyan or no tense is left out rather
  than guessed, so the grid speaks for the verbs it can name.
- Hebrew only. No plan, no target and no run of days anywhere in it.
- **The Russian strings are drafts** and wait for David's read.

### A stretch played says whether its text was on the screen — 2026-10-30

The research (ling-he, "listening vs watching", 2026-10-30) draws its line at whether the
text is on the screen, not at whether a picture is: reading while listening and captioned
video sit on one side, ears alone on the other. targum's two time figures split at the
picture, so nothing it kept could say how much of a reader's listening was without the
text. **Each `play` now records `text_on_screen`**, yes or no:

- **no** while the page is hidden (a locked phone, another app in front), while the
  listening view is open, and while Hear first holds the line's text back;
- **yes** otherwise, a film's picture included, since there is no captions-off state;
- **unknown** (NULL) on every play recorded before this and on every other kind, never
  filled in as a no.

Any of the three changing while the voice goes ends one stretch and starts the next, as
the picture does since "A part finished out of sight is heard, not read". The privacy
notice changed first: David approved clause 3.6's new words on 2026-10-30 ("…whether its
picture was shown, and whether its text was shown on the screen"), and the account page's
plain account says it in a line of its own. **Nothing on Your Progress reads it yet.** The
"N% of it without the text" line waits for enough of a record to be honest.
targum-internal#602.

### How you got here: two figures, the days active and the words of the period — 2026-10-30

David, 2026-10-30 (targum-internal#603, board 3 "Effort"), approving ling-he's research on
listening and watching the same day. It amends "2 · How you got here" in "Your Progress is
a story in three parts" (2026-10-09), its line "the three figures say the medium", "Time
and words are three serif figures" in "The mockups win on Your Progress" (2026-10-09), and
"Time and words on Your Progress, read from the account" (2026-09-20).

- **Two figures, not three: "Words read" and "Time listening".** Time listening is
  listening and watching added together, and under it one quiet line, "Including 4 h 1
  min of video", is left out when the watched part is nought. The research found the line
  that matters for a learner is whether the *text* was on screen, not whether a picture
  was: captioned viewing and reading while listening are on one side, ears only on the
  other, and a targum film always has its Hebrew on screen. Two time figures suggested a
  difference targum does not measure. The comparable products count one input figure in
  hours (Dreaming merges watching and listening; LingQ counts video as listening if at
  all), and keep reading in words. Watching is not added to words read: time is not
  words. A language with no recordings (`SILENT` in `progress.js`, Aramaic and Yiddish)
  keeps its one "Watched" figure.
- **A comparison line under each figure**, against the period of the same length before:
  "▲ 12% vs. last 30 days", "vs. last 7 days" on Week. The percentage is exact, by the
  rule of "How much of a text you know is an exact percentage": a change that is not
  nothing never rounds to 0%, and one that is not exactly 100% never shows 100%. A fall is
  ▼ in the soft ink, never clay; a rise is leaf mixed on ink, as the board draws it. All
  time has no comparison, and neither has a period whose earlier one holds nothing: no
  "new", no "∞". The arrow is hidden from a screen reader, which hears "Up" or "Down".
- **The period is a `.seg` at the head's end**, Week | Month | All time, the same control
  as the reading card's Day | Week | Month, `aria-pressed` on the live part. It replaces
  the tinted pills. Month opens.
- **"Days active · 21 of 30"**: a square a day of the period, 7 on Week and 30 on Month,
  leaf where the reader read, listened or watched that day in this language, by the
  account's record (David, 2026-10-30: "active", not "you read"). Its label is one
  sentence, "You were active on 21 of the last 30 days." No run of days is counted or
  named anywhere in it. *(2026-11-14: a daily goal the reader sets is counted over the
  same squares in the same period, and never as a run; see "A daily goal counts days,
  never a run".)* **On All time the grid is not drawn**: "the day strip" of
  twelve weeks of squares was retired here on 2026-10-09, and ninety squares under "All
  time" would bring it back while describing ninety days rather than all of them.
- **"Words this month"** (this week, all time): three bars with exact counts, each the
  length of its count against the longest. **New words met** is dictionary forms met for
  the first time, met as `occurrences.met` means it: inside a section the reader
  finished. **Saved** is words put on the list in the period, as the retired chart
  counted them (names, numbers and ignored words left out). **Now known** is words whose
  known date falls in the period. Both leave out the words ticked off in bulk on "Words
  you may already know" (`source = 'claimed'`; David, 2026-10-30): hundreds in a minute,
  and none of them new. The period is in the reader's own days.
- **Two records start on 2026-10-30, and neither is filled from before it.**
  - `word.known_at`: set by the account when a word's status becomes known, cleared when
    it leaves known, and synced with the word. Words that were known before it existed
    stay NULL; it is never guessed from `seen`, which moves with any edit.
  - `met`: one row per reader, language and dictionary form, with the first finish it
    was met in. Written when a finished section is measured on the push that carries it
    (`_measure_finished`), so nothing is worked out when the page loads. The first time a
    reader's language is written, the sections they finished before are read once, so a
    word met then is never counted as new.
  - Both count from the box's first start with this code (`began`). A period that starts
    before it says so in one line under the bars, "Counted since 30 Oct."; where the
    account has no such date the bar is left out rather than drawn at nought.
  - The privacy notice names both in clause 3.2 (2026-10-30), and the account page's
    "What we record as you go" says they are kept with the word list, outside the record
    its switch and Erase reach.
  - Both are the reader's own: exported with everything else, wiped with the account,
    and read by nothing that is shared. The `met` rows never reach the language tables
    or anything measured across readers ("private imports never train").
- **Gone**: the note "We count a word as read when…" and "The words you saved, week by
  week". The labels are capitalised, as the board sets them.
- **The Russian strings are drafts** and wait for David's read.

### A reader fetches nothing from any other site — 2026-10-30

David, 2026-10-30, so that "A served reader loads its files once" (2026-10-29,
targum-internal#559) could merge after QA passed it. The rule every entry below leans on,
*readers must fetch nothing*, is restated. Where an older entry says a reader fetches
nothing, read it as this.

- **A reader fetches nothing from any other site.** No script, stylesheet, font, image
  or recording comes from anybody else's origin, on any page, ever.
- **Opened in the browser from targum.page,** a reader may load its own stylesheets,
  scripts and recordings from targum's own origin, and the browser keeps them.
- **A reader saved for offline, or opened from disk, loads no files from anywhere.** The
  copy a save keeps and the file a build writes are whole, as they were.
- **A saved copy's calls to the reader's own account** — the signed-in check, text
  edits, voice — go to targum's own origin only. Offline they wait or fail quietly
  (David, 2026-10-30, choosing to word the rule to what readers already did rather than
  change it). A reader opened from disk makes none.
- **Nothing ever comes from another site.** *(2026-11-14: Your Words, which is not a
  reader, may call the reader's own Anki at `127.0.0.1:8765`, and loads nothing from it;
  see "Send to Anki talks to the Anki on your own computer".)*
- **Outbound links a reader chooses to click** stay the one exception for other sites,
  and `test_render.py`'s allowlist still pins them.
- **Why:** on the phone profile, opening a reader again cost the same 250 kB every time,
  under `no-store`. QA measured Ruth's returning visit at 824 → 644 ms LCP and
  252 → 39 kB once its files were kept (Obadiah 828 → 644 ms, 250 → 36 kB), with no
  request to another origin across eight request lists, and the reader off a disk at
  0 requests.
- **What holds it:** `test_render.py` (a built reader names nothing to fetch, and only
  the allowlist's links), `test_served_reader.py` (every file a served reader names is
  same-origin, its policy names no other host, and a save gets the page whole) and
  `test_offline_browser.py` (a reader off a disk makes no request at all, a saved copy
  opened offline loads no file, and a served reader asks only its own origin).

### A part finished out of sight is heard, not read — 2026-10-30

"A word is read when its page was turned past or its section was marked done" (Time and
words, 2026-09-20) had a hole the ling-he research found: a playlist that runs on with
the phone locked, or Play on with the listening view open, finishes the part, and the
finish counted its whole transcript as read on top of its minutes listened. A podcast in
a pocket was words read that never reached a screen. **A section finished while the page
is hidden or the listening view is open adds no words**; its time is still "listened".
A video finished with its picture up still counts its transcript, which was on screen.

And **the picture is read when a stretch starts**: putting it up or away while the sound
goes ends one stretch and starts the next, so a film watched and then put away is
"watched" up to that moment and "listened" after it, not all of it whichever way it stood
at the pause. targum-internal#602. The display is unchanged here (targum-internal#603).

### The level card says Reading level — 2026-10-30

David, 2026-10-30 (targum-internal#574), approving the linguists' words. It reverses one
line of "Your level, v3" (2026-10-29), "No visible heading", and nothing else in it.

- **"Reading level" heads the level card**, visible, as the card's own h2, above the
  letter. It is set as the ladder's "Texts by level" and the chart's "Words you knew" are
  beside it: the chrome's sans, 600, ink, 0.9375rem on a phone and 1.0625rem at a desk
  (§13). The section is labelled by it.
- **One heading, not two.** The visually hidden "Your level" h2 is gone. The key stays
  `progress.level.title`, and its English is now "Reading level".
- **The Russian, «Уровень чтения», is ling-ru's draft** and waits for David's read. The
  heading ships with it meanwhile, and David's read may still change it.
- While the card loads, or fails to, it is not drawn, and neither is its heading. The
  wait line and Try again stand alone, as before.

### A Russian verb's related verbs stand apart from its partner — 2026-10-30

David, 2026-10-30, on ling-ru's sublexical report: fix the aspect partner line now, and
give the for-a-while, begin and once verbs a line of their own. "The other aspect:
постоять" on стоять's card taught a learner something false, and on the 100 commonest
verbs OpenRussian's line was right as a whole for 66% of verb tokens.

- **The other aspect names true partners only.** For the 300 commonest verbs in the built
  Russian texts, targum's own reviewed list answers (`annotate/aspect_partners.json`),
  and where it says a verb has none — знать, стоять, ходить, помнить — no partner line is
  drawn. Every other verb falls back to OpenRussian as before.
- **A new line under it, "related:"**, names the verbs made from this one that are not
  its partner, each with what it adds, in brackets: "related: запла́кать (begin) ·
  попла́кать (for a while)". The kinds are for a while, a little, begin, once, there and
  back, and the whole time. On постоять's own card the line names стоять bare. It is set
  as the partner line is, the card's `verb` line, and the verbs are in the text's
  language.
- **The Russian interface strings are ling-ru's drafts** and wait for David's read:
  «родственные: », «какое-то время», «немного», «начать», «один раз», «туда и обратно»,
  «всё время». So does the list itself (`reviewed` is empty until he has).
- OpenRussian is credited only on a page that quoted it: a partner from targum's list
  quotes nothing of theirs. Render time only; no text is re-annotated.

### How much Hebrew you understand is measured on a fixed yardstick — 2026-10-30

David, 2026-10-30 (targum-internal#575). Mockup:
https://claude.ai/artifact/5AnMG45gazXFYkGP26XykC. Built the same day (targum-internal#579
for the yardsticks, #575 for the card); "As built" below records what the build decided. The
sources below follow ling-he's licence report (`yardstick-sources-2026-10-30.md`). It
replaces the "Words you knew" card of "Your level, v3" (2026-10-29) on Your Progress.
**It is a new metric**, not a new drawing of the old one.

- **The card is "How much Hebrew you understand"**, with the subtitle "Words you know in
  [picker ▾]". The picker offers four yardsticks: everyday conversation, a news article,
  classic literature and the Bible. Each option shows its own percentage, and the card draws one
  line at a time.
- **News is the default for everyone.** Nothing about the reader picks a yardstick for
  them.
- **The choice changes this card only.** It never moves the reading level, the letter,
  the words to the next rung or Texts by level. Those keep their own measure.
- **The measure is coverage on a fixed list.** For each register there is a fixed
  word-frequency list. The figure is the share of that list's running words, weighted by
  frequency, that the reader's known words cover. The yardstick does not move, so the
  line moves only when the reader learns words, never because of what they chose to
  read. That is the difference from "Words you knew", which was the share of what they
  read, so it could fall when they read something harder.
- **What they read stays, as one small line.** The sentence is "You know 87% of the
  words in a typical news article, up from 79% in August.", with "In what you read this
  month you knew 91% of the words." under it, small.
- **Week or Month.** Day is removed from this card's `.seg`.
- **Exact percentages**, under "How much of a text you know is an exact percentage"
  (2026-10-29) and with its functions (`level.known_percent`, `level.page_share`). Under
  100% never shows as 100%, and above 0% never shows as 0%.
- **We count every yardstick ourselves** with the DICTA lemmatizer, never from a
  ready-made spelling list (David, same day, on ling-he's licence report). Conversation
  is OPUS OpenSubtitles v2024 Hebrew, cited. News is our own news feeds, the ones
  `search_sources` reads, with only the counts stored and never an article's text.
  Classic literature is Project Ben-Yehuda's public-domain dump. The Bible is our own
  count from OSHB, written out by `scripts/count_tanakh.py`, and that must not rename the
  annotator.
- **Function words and names are left out** of the weighting.
- **The yardsticks keep up.** As shared library texts and news-feed texts are imported,
  their counts are added. A reader's private import is never counted until David decides
  otherwise ("private imports never train"). He did, on 2026-11-01: see "What learners
  bring is counted in the tables, never kept", which pools them under a register of their
  own and leaves these four as they were.

**As built** (2026-10-30):

- **A list is a snapshot, made once a month.** `targum tables snapshot`, run by the
  nightly `targum-tables` unit after its sweep, writes `yardstick-<register>-v<N>.json`
  (the commonest 20,000 content lemmas, each with its share of the list's running words)
  to the box's tables directory, never the repository, and no page serves it. A list
  stands until the month turns (David, 2026-10-30, on the language tables' question 4),
  and every reader's line is then recomputed against the new one. *(2026-11-20,
  qa-claude on targum#1343 and #1345: a list is not replaced by counts that lack one of
  the sources it was made from, so a list made from an outside corpus is not dropped by a
  ledger that never held that corpus's counts. A changed rule, or `tables snapshot
  --force`, writes anyway, and the lists made of what readers bring may still shrink.
  The way a laptop-counted list reaches the box is `tables push --register`.)*
- **A yardstick with no list is left out of the picker**, never shown as 0%. A register
  gets its first list once it holds 50,000 counted words, so no list is frozen for a
  month on a handful of texts. Where news has none yet, the picker opens on the next of
  conversation, news, literature, the Bible that has one.
- **The line is drawn from the day each word became known** (`word.known_at`, "How you got
  here", 2026-10-30). The words known before that record began, on 30 October 2026, are
  the line's starting share; nothing before that day is drawn or guessed, and "Counted
  since 30 Oct." says so under the line. Until there are two points the line's place
  says "We'll draw the line once there are two weeks to show.", and the card opens on the
  coarsest of Week and Month with two points, Week before there are.
- **Points are labelled with their exact percentage** above each dot (the first and last
  only past six), and the scale runs from a round tenth under the lowest point to 100%,
  a dashed rule at the top. One hue, leaf; the line never falls, because a word only
  joins it.
- **"Up from"** compares the last point with the first in view: "in August" on Month,
  "last week" or "in the week of" and its Monday on Week. A line that has not moved
  says the figure alone.
- **The picker is a listbox under its button**: arrows move, Enter chooses, Escape
  closes, each option 44px under a thumb. The choice, and Week or Month, are remembered
  in this browser only.
- **Only Hebrew has yardsticks.** A language without one keeps "Words you knew" as it
  was, and so does a Hebrew reader who knows no word on any list yet. *(2026-11-19,
  targum-internal#752: Russian and French get conversation and news lists of their own,
  counted with the reader each language's builds use and never with anything bought, and
  filed `ru:conversation`, `fr:news` and so on, so no list is read off another language's
  words. The card shows for them once a list lands, titled "How much Russian you
  understand" or "How much French you understand". Russian conversation is a sample of
  OPUS OpenSubtitles v2024, counted on the laptop; Russian news is the box's own nightly
  count. French waits: its words are read by the model, and a count never spends.)*
- **The Russian strings are drafts** (ling-ru, shipped for David's later read).

What it keeps: every figure is a real count over a stated list (§6), nothing on it
spends, and "never a level and never a score" holds. A share of a fixed list's words is
a fact about that list and this reader's words.

### Your level, v3: the letter leads, the words to go are counted — 2026-10-29

David, 2026-10-29 (targum-internal#561), three calls after a read of the v2 mockup and a
fourth the same day on the numbers, over design's review and ling-en's, ling-he's and
ling-ru's copy. Where those two files say "Roughly", "more", a rounding or a footnote, this
entry wins. It reverses five lines of "Your level leads with what you can read"
(2026-10-28) on Your Progress: the visible "Level" heading, the foot line as the only
level, the bar with no numbers, the ulpan explainer and "Not yet". It reverses "Native is
one level, B2 and up" ("A badge is a promise, checked", 2026-10-12) for the texts' own
levels, and "The ladders say what they are" ("The copy audit's answers", 2026-09-28,
which dated it 2026-08-24) on this page. It extends the reading line ("what you knew of
what you read, month by month", 2026-09-27) to days and weeks.

- **No visible heading.** A visually hidden h2, "Your level", names part 1 for a screen
  reader, and the section is labelled by it.
- **The card is the level and nothing else.** The ulpan letter leads alone with its
  geresh (ד׳, never "dalet ד"), at the page title's step (1.9375rem), in Noto Sans Hebrew
  600, in ink; hidden text before it says its name ("Ulpan level dalet") and the glyph is
  hidden from a screen reader. "About B2" sits on its baseline in `--ink-soft`. French,
  Russian and Italian lead with the CEFR level in Source Sans 3 600 instead, with no
  second scale. The 600 cut is carried as a subset of the Hebrew letters, the geresh and
  the plus, beside the Regular readers already load: never a synthesised bold, and
  nothing fetched.
- **A bar toward the next rung, then the exact number: "637 words to ה׳".** The bar fills
  from this rung to the next on the measure the rung is reached by. The number is ling-he's
  conversion of the same gap: the weighted words left, divided by the average weight of
  the words the reader marked known in the last 30 days (failing that, the weight of the
  band above the one most of their known words sit in), rounded up to a whole word and
  otherwise unrounded. The European scale counts its commonest words one by one, so its
  gap is the number. **No "Roughly", no "more", no rounding to fifties.** Then the one
  press, "Show texts you can read now". No ulpan explainer *(reversed 2026-11-03, "The
  ulpan letter says what it is")*. At the top rung there is no
  bar and no number; the press stays. The bar stays `aria-hidden` ("See all keeps one
  level, and the bar is not spoken", below): the words line is what a screen reader hears.
- **Week one** keeps the bar and "{n} words to א׳" on the "Start with beginner texts."
  card, and its button says **"Start learning"** (David, 2026-10-29), which still opens the
  first beginner conversation.
- **Texts by level runs A1, A2, B1, B2, C1, C2, then Past C2**, always, for a language with
  a word ladder ("A level with nothing at it is not a row", 2026-10-28, gives way). A row
  the reader's words cover says "Easy for you" or "Next", decided by texts as before, and
  "{n} you can read now". A row above the reader's words says "{n} words to go", exact,
  from the same function as the card, so the C1 row's number is the card's ה׳ figure.
  Past C2 has no threshold and no number. A row with no texts is plain text with no
  chevron. Aramaic keeps its climb of Targums.
- **A Native text is placed by the vocabulary it needs** (the text ruler): the frequency
  rank of the commonest words that cover 85% of its ranked running words, read off the
  lemma index beside the catalogue, against the thresholds the reader's level uses
  (dalet 6,500, hey 9,000, vav 12,000). It is B2 at least, and past the top rung it is
  Past C2 (`past-C2`). **Calibrated, not 95%** (David chose "calibrate first", same
  day): at 95%, as first specified, 10 of 11 built Hebrew Native texts and 37 of 59 the
  shelf calls A1 measured past vav. At 85%, with forms the frequency list never ranked
  left out of the count (4% of Hebrew running words: lemma spellings, transliterations,
  missed names), the shelf's A1 and A2 texts land at B1 or below and the Native ones on
  B2, C1 and C2, none past vav. The ulpan only: the European scale's rungs count known
  common words, not a rank, so French, Russian and Italian Native texts stay on B2 until
  that scale has a ruler. It runs locally, stores nothing new and spends nothing; a Native
  text the index has not counted stays on B2. `levelmap.text_level` and `cefr_rows` move together, and `B2+` stays as an alias
  for B2 to Past C2, so old Library addresses still open and the stage standard's floors,
  stated at B2 and up, still read one number.
- **Short and authored conversations keep their written level** (2026-10-29, after
  "The key", 14 words, was listed at C1). A conversation targum wrote takes the level it
  was written at, never the measure: on the scenes path (`scene-NN`) and the Russian
  scenes (`scene-ru-NN`) rungs 1 to 3 are A1 and rungs 4 to 6 A2 (David, same day), and
  the Conversations (`scene-he-NN`) are B1. A scene whose file is not on the machine has
  no rung to read and is measured, never placed Native. Under
  100 words no text is placed Native by the measure, since the 85% point of a 14-word
  text rests on two words: below it a text with a written level takes that, and any
  other is unmeasured. The shortest Native text on the shelf that is not a scene is 143
  words. `text_level`, `cefr_rows` and the stage floors read the same rule.
- **"Words you knew" draws by Day, Week or Month**, a `.seg` (44px on a coarse pointer, as
  every `.seg` now is). The default is the coarsest view with two points; a choice
  remembered in this browser wins. The sentence is an exact percentage: "In October you
  knew 91% of the words you read." (#560 makes that the rule everywhere). "We count only
  the sections you finish." is gone. `/account/reading` sends day buckets per language
  in the reader's time zone, from the `reading` rows' own `at`; weeks and months are summed
  in the browser, sums of words and never an average of shares. Nothing new is stored.
  **A fall is drawn and not explained** (David, 2026-10-29): the "It fell because…" line
  is cut in every language, reversing that sentence of 2026-09-27.
- **At a desk, two even columns**: the card with the chart under it on the left, the
  ladder on the right, ending at about the same height.

What it keeps: every figure on the page is a real count or a stated conversion of one
(§6), nothing on it spends, and the foot line's rung is the measured one, never the
declared one.

### See all keeps one level, and the bar is not spoken — 2026-10-29

From qa's review of targum#975 (targum-internal#554), with David's word of 2026-10-29.

- **See all's Level menu is gone.** It chose the band (Read it now, A stretch, Hard for
  now) and stood beside the text level's chip ("Beginner · A1"), so "level" meant two
  things in one row. David: "remove it, we just need the other level". What links into a
  band still opens it: `#see/<band>` from a shelf's See all, and Your Progress's
  `#see/now/level/<level>`. The band then shows as a chip beside the level's, in the
  band's own name ("Read it now ×"), and clearing it keeps the level. The shelves are not
  the menu and stay. Both chips sit on the card ground with the menus' rule, because
  teal on the teal wash is 4.28:1, under §4.
- **The bar toward the next rung is `aria-hidden`.** As a `progressbar` its value was
  read as "38 percent", against the section's no-percentages rule. Named by the Next line
  beside it, it read that line twice, and three times in Russian. The Next line is now
  heard once, as text, and the bar says nothing. How far the reader is toward the next
  rung is not spoken until Level v3 (targum-internal#561) adds the visible "{n} words to
  ה׳" line David approved. #554 adds no string for it.

Supersedes "a `progressbar` with its name" in "Your level leads with what you can read"
(2026-10-28), and the three menus of See all in "The Library stands on the ground".

### How much of a text you know is an exact percentage — 2026-10-29

David, 2026-10-29 (targum-internal#560): "show exact percentages - as a general rule,
remove all this 'of every' language in what we do." Where targum tells a reader how much
of a text's words they know, it gives the exact share as a whole percentage, with no
"about" and no count in ten: "You know 72% of the words here." / «Вы знаете здесь 72%
слов.» This reverses the count in ten that the press card, the text card, the add page's
found rows and the chat said since 2026-09-27. The Tanakh map's sum says "90% of the
words or more", not "nine words in ten".

- **One sentence everywhere.** `level.known_line` says it in English for the chat's
  tools and home's suggestion. `bring.js`, `card-text.js` and the add page say it from
  the same catalogue key in the page's language. The chat prompt tells the model to say
  it the same way.
- **Exact, and never rounded into a lie.** A share under 100% never shows as 100%, and
  a share above nothing never shows as 0%. Only a text the reader knows all of says 100%,
  and only one they know none of says 0%.
- **What stays.** "Never a level and never a score" (§6) holds: a percentage of a text's
  words is a fact about the text and this reader's list, not a grade. Your Progress's
  month-by-month line went exact the same day with Level v3 (targum-internal#561). The
  landing page's "no percentages" rule was about other figures and is untouched.

Supersedes the count in ten in "A haser word counts as the male word the reader knows"
(2026-09-27), the text card's sentence in "A card in someone else's chat" (2026-10-06),
and "The count in ten stays on the press card" in the shelf-row entry.

### The pages in front of the account load their files once — 2026-10-28

Approved by David, 2026-10-28 (targum-internal#549, from builder-3's speed pass of the
same day). The front door, a text's public page (`/library/<id>`), About and the legal
pages joined the desk's list (`PUBLIC_PAGES` in `render/builder.py`). "A desk page loads
its files once and keeps them" (2026-10-18) had left them inline, grouped with readers as
"the front door and every page in front of it". None of them is ever opened off a disk
or kept by the worker, and each carried 65 to 122 kB of faces and up to 290 kB of CSS
under `no-store`, again on every page a visitor opened.

- **They work the way desk pages do.** A browser that has not kept the files gets the
  page whole, and `warm.js` fetches the files after `load`. A browser that has kept them
  gets the page with its files named by address. The policy is still read off each page
  as sent, and nothing is `'unsafe-inline'`.
- **A stranger's first page warms only what the public pages use** (David). That means
  their stylesheets, their two scripts and the faces they wear in the page's language
  (`public_files`). It never includes the desk's scripts, the Library's catalogues or the
  other language's faces. Warming the desk's whole set would have been about 0.9 MB in
  the background. The kept-files cookie then holds the public set's name. A page is
  named by address only where every file it names is in the set the cookie vouches for.
  So a desk page, whose files no public set holds, is still sent whole and warms the
  desk's set, which holds the public one.
- **The cookie is the one clause 3.13 names** (David: the notice covers it). It keeps
  the same name, and its value is a set's hash, the same for everybody on the build.
- **A first visit wears the platform's face for a moment** (David accepted it). This is
  2026-10-23's trade for the desk, now on the front door: the faces go on at `load`, and
  the swap moves the layout (CLS 0.18 on the phone, against 0 before). Once they are on,
  the page is pixel for pixel what it was, at 390 and at 1440.
- **Measured locally** on §14's phone profile (4× CPU, Slow 4G):
  - a first visit's LCP went from 1.13–1.28 s to 0.78–0.91 s;
  - a visitor's second page went from 95–112 kB to 6–10 kB. Its LCP fell within the
    laptop's noise: 0.96–1.49 s against 1.10–1.48 s over paired runs;
  - the warm-up after a stranger's first page is 188 kB in English and 272 kB in
    Russian, where the desk's whole set was about 0.9 MB.
- **The public Library joined them on 2026-10-29** (targum-internal#558, from builder-3's
  signed-in speed pass). `/library` signed out and its kind pages (`shelf.html.j2`) had
  been left off the list, so they still carried 65 kB of faces and 119 kB of CSS on every
  visit. At 1.17 s on the phone it was the public page nearest the line. It is never
  opened off a disk either, and it warms and keeps the same public set.
- **How it works, the credits, `/connect` signed out and `/aliyah` joined them on
  2026-11-13** (targum-internal#484, from ops' Slow 4G pass of the live site). They had
  been missed the same way, so each still carried 67 to 96 kB of faces in its head, and
  nothing painted until those had arrived: `/how` at 1.54 s, the other three at 1.22 to
  1.31 s. None of them is opened off a disk, framed by a host or kept by the worker. They
  warm and keep the same public set, which grows by their own stylesheets and
  `/connect`'s script: 158 to 204 kB in English and 244 to 289 kB in Russian.
- **Amends** the "What it does not overturn" paragraph of 2026-10-18. Readers, contents
  pages, built indexes, the weekly and series pages, prints, cards in a host's
  frame and Saved on this device still carry their files inline. *A reader still fetches
  nothing.* (Amended on 2026-10-29 by the entry below: a reader on disk still fetches
  nothing, and a reader opened on the site loads its own files from the site.)

### A served reader loads its files once — 2026-10-29

Approved by David, 2026-10-29 (targum-internal#559, from builder-3's signed-in speed pass
of the same day, #552). "A reader fetches nothing" (§11 and every entry above that leans
on it) now means **a reader on disk, and what leaves the server as a copy**. (Restated
as a rule on 2026-10-30, the entry "A reader fetches nothing from any other site".) A reader
opened on targum.page loads its stylesheets, scripts, faces and recordings as files from
targum.page, and the browser keeps them. On the phone profile Ruth was 156 kB gzipped and
a scene 332 kB on every open, the same files each time under `no-store`. Ruth's reader
stood at 1.9 s with the files warm and 2.9 s cold, against §14's 1.5 s.

- **The page on disk does not change.** A build still writes every reader whole. It is
  what opens off a disk, what a save keeps for offline, what a download hands over and
  what `test_render.py` holds to fetching nothing, under the same allowlist.
- **The server names the files on the way out** (`served_page`, `served_reader`). A
  browser *opening* a reader (a navigation) is handed the page with each block that is
  exactly one of today's files written as its `/assets/` address, as a desk page names
  them, and with its recordings as `/clips/<hash>.<ext>` files behind the account. Put
  back, the files make the page byte for byte (`carried`). A block that is not exactly
  today's file, in a reader built before the file changed, stays inline, so a stale
  reader still works. The first-visit rule holds too: a browser that has not kept the
  files gets the reader whole and fetches them after `load`. A desk page warms a reader's
  files with its own (`reader_files`).
- **Only from the site.** Every file is same-origin, under the page's own policy (`'self'`
  joins `script-src` and `style-src` only where the page names a file). Nothing is
  fetched from anyone else: the outbound links a reader chooses stay the one exception.
- **A copy for offline stays whole.** A save asks without navigating, so it gets the page
  as it stands on disk. A page that needs its files beside it says so
  (`X-Targum-Linked`), and the worker never keeps it as the saved copy. So a saved text
  is no longer refreshed by being opened online: it stays as it was saved until it is
  saved again. That is the price of a copy that opens on a plane with nothing else.
  *(Amended 2026-11-14: an offline copy is refreshed, whole, when its text is opened
  online; see "An offline copy follows its text when opened online".)*
- **Not covered at first:** the Torah portions' and daily cycles' readers, which strangers
  open under their own addresses, kept their files inline, like the shared shelf's public
  pages did before #549. Since 2026-11-08 (targum-internal#661) they are named the same
  way: `/assets/` is open to anybody, and a browser that has not kept the files gets the
  page whole, as any page does. Their recordings were already files beside the pages
  (`reader/audio/`), so nothing of theirs goes to `/clips/`, which is behind the account.
  A weekly issue's reader (`/weekly/read/…`) followed the same day (targum-internal#662),
  the same way. Only the earliest issues carry a recording inline, and it stays inline
  for the same reason.
- **Measured** locally on §14's phone profile (4× CPU, Slow 4G), on the live Ruth and
  scene readers served by a local `targum serve`, master against the change. With the
  files kept, Ruth's LCP went from 1.34 s and 159 kB to 0.69 s and 14 kB, and the
  scene's from 0.85 s and 325 kB to 0.66 s and 14 kB (its recording waits for Play).
  A first visit, still sent whole, went from 1.35 s to 0.97 s for Ruth and stayed at
  0.89 s for the scene.

### On a phone, Back closes Talk before it leaves the page (2026-10-28)
Opening the sheet adds one step to the history, the only one a panel adds. Back closes the sheet; the next Back leaves. Closing it any other way removes that step.

### The back office counts the beta's gate in one row — 2026-10-28

Approved by David, 2026-10-28. Beta's gate is a second text and Launch's go/no-go
(targum-internal#486) reads week 4, from the weekly table of 2026-10-15 (targum-internal
#458). Under the weeks, one more row: **Since the beta, 2026-10-19**, every week from
batch one's on, each column added up, under a rule in ink and set in ink at weight 600,
the way a ledger draws its total. The alpha's readers before batch one stay out of it.
It is still counts, "3 of 6" out of those who have had the chance and "too soon" until
anyone has, never a percentage and never a name. A second text now has to come on a later
day than the first day the reader read, not the day they were let in, so a late first
evening of two texts is one visit, not a return.

### On Words, the way back to a text stands in for Your Progress's (2026-10-28)
On Your Words opened from a text, "← Back to <text>, where you stopped" stands in for "← Your Progress" while it shows (approved by David, 2026-10-28; targum-internal#547).

### A named back beside the mark, in the reader and Theatre (2026-10-28)
The mark stays and still goes to Your targums. When the bar is out, a named back stands beside it and returns to wherever the text was opened from, or to Your targums when there's no origin. It fades with the bar and comes back the same ways, plus a tap on the top strip on a phone. In Theatre the mark and the back stay at the reader's 55% while a video plays, never invisible.

### Your level leads with what you can read — 2026-10-28

*(Partly superseded on 2026-10-29 by "Your level, v3", above: the heading, the foot line
as the only level, the bar with no numbers, the ulpan explainer and "Not yet" are gone,
and the rows run to C2 and Past C2.)*

Approved by David, 2026-10-28 (targum-internal#553), after five reviews (ling-en, ling-he,
ling-ru, design twice) and three calls of his the same evening; the lines quoted here are
ling-en's and ling-ru's reads of targum#975, approved by him as written. A beta reader read "Kids'
stories 74%" as a score, and the ladder of percentages under "Where you are" said nothing
a new learner could use. Part 1 of Your Progress is now **Level** («Уровень»), and this
reverses two lines of "Your Progress is a story in three parts" (2026-10-09): the ladder
of kinds of text, and the retirement of the ulpan and CEFR rung from this page, which
comes back as one line at the foot.

- **The rows are the texts' own levels, not kinds of text** (David: an easy video is
  easier than a hard conversation, so a kind has no one difficulty). "Texts by level":
  Beginner · A1, A2, B1, B2 and up, each text placed by the rule the stage standard counts
  the shelf by (`levelmap.text_level`, the same as `cefr_rows`: the Easy spec in full is
  A1, the rest of Easy A2 *(2026-11-15: A1 is Easy's two ceilings and short, the floors
  dropped; see "A1 is Easy's two ceilings and short")*, Simplified B1, Native B2 and
  up), from the catalogue's own
  `difficulty` and `sentence`. An unmeasured text, and an older Hebrew, is on no row. A
  level with nothing at it in the language is not a row. Aramaic keeps its climb of
  Targums (2026-10-25), which no level has been measured for, without links or counts.
- **Each row is "Easy for you" with a tick, "Your next step" on the leaf wash, or "Not
  yet"**, and where it has any, "N you can read": the texts at that level on the Library's
  Read it now (90% of a text's words known, a built copy's measure over the catalogue's,
  rounded as `/readers` rounds it). A level is easy for you where more than half its
  measured texts are on that shelf, and every level below the hardest easy one is easy
  too. The row opens `#see/now/level/<level>` where it counts texts, so the Library shows
  exactly N, and `#see/level/<level>` where it counts none.
- **The card says what you can read.** "You can read A2 texts on your own." (beginner
  texts, B1 texts, texts at B2 and up), "Your next step is B1 texts." and one filled press,
  "Show texts at your level", to Read it now. At the top row the second line says
  "That's the hardest level in the Library."
- **Week one names no level.** Before any level is easy: "Start with beginner texts.",
  "Conversations use the most common words, so they're a good first pick." where the
  shelf has them, "You've marked N words as known so far." and "Open a conversation".
- **The Library filters by a text's level.** Its shelf rows carry each text's level
  (`cefr`), and See all answers `#see/level/<level>` and `#see/<band>/level/<level>`, so
  the address survives a reload. The level shows as a tinted chip beside the menus, "Beginner
  · A1 ×", which clears it and keeps the band and is read aloud as "Remove the Beginner ·
  A1 filter"; the title names it ("Beginner texts in
  Hebrew"); an empty one says so with the way to every text. The level lives in the address
  only: the shelves and any other address let it go. `#see/kind/<kind>` still works.
- **No percentages anywhere in Level.** The chips, the shares and the "you know N% of its
  words" titles are gone; the server no longer sends a share.
- **The foot line is the only level**, and only the measured rung (`level.py`, from the
  first rung reached), never the declared one (2026-09-19 stands). *(Since 2026-11-04 the
  words check's rung, labelled, until the marks reach one: "Your level comes from your
  words check until your marks reach one".)* Hebrew says both scales
  in one line, and says what an ulpan is for a reader outside Israel: "In ulpan terms
  you're at aleph plus (א׳+), about A1 on the European scale. Ulpan is Israel's Hebrew
  course for new immigrants, and its classes run from aleph to vav." French, Russian and Italian: "On the
  European scale you're about B1. It runs from A1, for beginners, to C2." Aramaic and
  Yiddish have no foot line. The letter carries its geresh and sits in its own
  right-to-left run, the plus after the geresh.
- **Under it, a bar toward the next rung, with no numbers**: a 4px leaf line on the desk's
  track, filled from this rung to the next on the measure the rung is reached by (weighted
  words for the ulpan, the commonest words for the European scale), "Next: bet ב׳" or
  "Next: B2" beside it. The bar is `aria-hidden`, so a screen reader hears the Next line
  once and no figure (2026-10-29, "See all keeps one level, and the bar is not spoken").
  No bar at the top rung.
- **"Conversations" replaces "Dialogue"** as the scenes' and dialogues' name: the Library's
  door, its Kind filter and a row's kind ("Conversation · 3 min"), home's cards and the
  reader's list («Разговоры», «Разговор»). David, 2026-10-28, overriding "Dialogue, Chat
  History, and no Practise with nothing to practise" (2026-10-10). Ids and addresses are
  unchanged: `#see/kind/dialogue` still opens them.
- **The step labels lose their numbers.** "1 · Where you are" went with its section, and
  the other two read "How you got here" and "What next".

What it keeps: every figure on the page is a real count (§6), nothing on it spends, and
"what you knew of what you read, month by month" stays under Level as a card of its own.
`test_progress_js.py`, `test_progress_level_browser.py` (every state at 390 and 1440, none
with a "%"), `test_library_js.py` and `test_library_states_browser.py` (the level address
and its chip) and `test_touchstones.py`
(`test_each_ladder_count_is_its_library_shelf_count`) pin it.

### A text you brought, rewritten at your level — 2026-10-28

From the LingQ comparison of 2026-10-27 (targum-internal#535; David decided it starts
before Launch). LingQ's Simplify lesson is popular and sits on its top tier only. targum
already wrote the weekly at three levels, and nothing for a text a reader brought.

- **Only a text you brought, in a language with a ladder.** The ⋯ menu's *This text*
  group has **Rewrite at my level** under Correct the text, on the same texts and behind
  the same door (`correct.own_folder`): never a library text. Hebrew, French, Russian
  and Italian, the languages a level is a place on. A licence that forbids derivatives
  refuses in a plain sentence ("This text's licence doesn't allow changing it, so we
  can't rewrite it."); a text you brought carries no licence we can read, and its rewrite
  stays yours alone, as its translation does. Up to 6,000 words: a book is a chapter at a
  time everywhere else too.
- **The level is targum's to say, and yours to change.** It is the weekly's own words,
  "Easy · 1,000 words" or "Simplified · 3,000 words", chosen at or under the rung your
  marked words reach, or the one you named on arrival until they reach one: A1 and A2
  read Easy, A2+ and up Simplified. Never over you, so the rewrite is one you'd follow,
  Read it now rather than A stretch. The weekly's third level, Native, is not offered: it
  is not simplified, which is what you brought. The model is asked for the weekly's
  sentence lengths and the commonest words, in the same language, keeping the facts,
  names and order, adding nothing; Hebrew comes back unpointed and is pointed by the
  pipeline like every modern text.
- **One press, said before it is pressed.** The row opens an offer over the text in the
  correcting bar's frame: what it does ("We'll write this text again in simpler words, as
  a new text linked to this one."), **Write it for** with the level, "Uses none of your
  credits" because a text costs none, **Rewrite it** (teal) and **Cancel**. The press is
  `/text/rewrite`, claimed through `Library.press` and so `Library.claim`, for the
  rewriting and the build of what comes back on one receipt. The page follows it and
  opens the new text when it is ready.
- **A new text, linked both ways.** The rewrite is a text of yours like one you pasted,
  built and worded by the ordinary pipeline, with its own title as the model rewrote it.
  It says over its text "Rewritten for Easy · 1,000 words from" and the original's
  title, linked; the original says "Also written for Easy · 1,000 words:" and the
  rewrite's. `rewrite.json` and `rewrites.json` beside each keep the pair.
- **A chat or a connector offers it with a link.** `quote_rewrite` returns the text's
  page with the offer open (`?rewrite=1`) and nothing else: it prices nothing and makes
  nothing, and the press is the reader's on targum's page, as Hear this section's is.

What it does not change: the original, which is never touched; the weekly's own writer
and voice, which stay private and are not what writes this; and Correct the text.

### A Hebrew beginner's one card is their next scene (2026-10-27)
- **The order:** Scenes 1–100, then 101–240, then the B1 Conversations, each its own series (targum#953), so numbers never cross.
- **Who:** a Hebrew reader whose stored rung (`person.declared`) is aleph or bet (bet added by David, 2026-10-28), or who has said none, while nothing is measured; a measured level outvotes the stored one. Signed out counts as nothing said. Home's single suggestion card becomes their next unfinished scene, with its picture and one line ("Your next scene" / "Start here" on the first).
- **Skip and move on:** it skips a scene they'd follow 95%+ of from their own known words. Once their measured level is past the scenes, the card goes back to the ordinary suggestion.
- **Still one card** inside "Home is Continue and one card of rows": Continue leads, and nothing spends.
- **Library:** a Start here shelf for the same order, and a **Dialogues** door among Browse by kind. Scenes 1–240 are one collection, Scenes, with nothing that splits 1–100 from 101–240 (David, 2026-10-28: "there should be no distinguishment, also we'll add more soon"): its order is built from the scene numbers, so a scene 241 joins it without a new collection.
- **Russian too** (2026-11-05, targum-internal#630, under #628's parity): the same card and the same Start here shelf for a Russian reader, from Russian's own series (`scene-ru-NN`, 114 scenes, A1 and A2) and never Hebrew's. The cut is below B1 on the CEFR ladder, measured on the reader's Russian. The rung a person names on arrival is an ulpan rung and says nothing of their Russian, so for Russian it counts as nothing said; only a CEFR rung said below B1 would count. French joins when it has scenes.

It does not overturn: no streaks or counts to beat; the gap is never shown on welcome back; easiest-first lives in the Library.

### Sentences: dictation and fill the gap — 2026-10-27

From the LingQ comparison the same day (targum-internal#534): LingQ reviews in five ways,
and targum had Practise these and the grammar rounds and no dictation or cloze. David
decided it starts now, before Launch. Dictation suits a reader whose recordings are
already timed line by line.

- **Sentences is the fourth tab** beside Words, Phrases and Grammar (`/sentences`), drawn
  as Grammar is: the two practices as a list on the left, each with Start or a line saying
  why it is not offered yet, and a line at a time in the practice card's frame beside it.
  Five lines of each, drawn at random from the sections the reader finished ("Met" means
  a section you finished, 2026-09-28), and five new ones on the next visit.
- **Dictation plays one line, and the reader writes it.** Play the line plays it from its
  clock in a recording the text already has: the reader's build asks the question
  (`builder.on_disk` asks `speech`'s), so it is the same recording the reader plays, an
  import's, a voice already paid for on Hear, a scene's voicing or the reading attached
  to the source. A line with no clock is never offered, a line of 3 to 14 words and at
  most 12 seconds is, and nothing is voiced for this page: a text with no recording has
  no dictation. The file is handed over as a `/heard` token (2026-10-06), which opens that
  one file for twenty minutes and names no path. Check shows "It said:" and the line with
  the words the reader missed or wrote another way marked in teal, as the practice card
  marks a word, then "You wrote:" with the words the line does not have struck through,
  then the translation. Every word right is "Every word is there.", and nothing more.
- **Fill the gap takes out one of the words being learned** (steps 1 to 3), in a line
  drawn from the texts it was met in, with the line's translation under it. Check says
  "Yes, {word}." or "It's {word} here." and marks the word in the line.
- **What is forgiven in a comparison.** Words are matched in order, the longest run the
  two share. Forgiven: the points and the chanting marks, with the maqaf, paseq and sof
  pasuq read as the space or stop they are; a final letter written as its plain form or
  the other way round; a vav or yod written in or left out, because full and defective
  spelling are both Hebrew and a pointed line is usually defective (הוא and היא still
  differ: a letter changed is not a letter written in); the stress mark and ё in
  Russian; capitals; punctuation. Nothing else: a wrong letter is a different word, and a
  French accent is spelling.
- **Nothing is scored, nothing is kept and nothing is sent.** No percentage, no count of
  words right, no schedule ("Your Words is one table and a practice card": targum keeps
  none). The comparison is made in the browser (`sentences.js`); the server is asked for
  lines and never told an answer, so there is no row to export or forget. "2 of 5" is
  where the reader is in the five.
- **A word's stage moves only where the reader presses it.** Neither practice writes a
  stage or offers the control: the stage is pressed on Practise these or the word's card,
  as before. A gap answered right is not a word known.
  *(Amended 2026-11-14 (D6): a word in dictation's "It said:" line opens its card on a
  tap, Known by ear included, and the press is still the reader's; see "A word can be
  known by ear, and only the reader says so". Fill the gap is unchanged.)*

### The owner of a text corrects its words, and cuts it into parts — 2026-10-27

From the LingQ comparison of 2026-10-27 (targum-internal#533; David decided it starts
before Launch). A reader could write a note on a word and propose a meaning, and nothing
else: a transcript that misheard a word kept it, and a long talk was one page. On LingQ
losing the way to fix a transcript was a live complaint that day.

- **Only a text you brought.** The ⋯ menu's *This text* group has a row, **Correct the
  text**, on a text in your home whose source is yours — a link, a file, a recording —
  and not the catalogue's. A library text never draws it, even as your copy in Your
  targums, and a reader's correction of one is still a proposal on the word's card
  ("An editor settles a reader's proposal", below). The server holds the same line
  (`correct.own_folder`), so a door shut only in the page is not the only door.
- **Correcting is a mode, and a line is the unit.** The row puts the page in correcting:
  a quiet bar over the text says "Tap a line to correct it." with **Done** at its end,
  and a tap on a line opens it under itself as a field in the reading face, with
  **Save** (teal, a working action), **Cancel** (bordered in ink) and, at the end of the
  row, **Start a new part here** or, on a line that already starts one you made, **Join
  with the part before**. While correcting, lines are reached by Tab and opened with
  Enter (§14, 3). Esc closes the field. A tap on a word opens the line, not its card.
- **The corrected line, and only it, changes.** A line's id is its place and its text, so
  it takes a new id and every other line keeps the English, the words, the pointing and
  the clock it had. Its words and pointing are read again on the box, for nothing; a
  word the correction left alone keeps its clock in the recording and a word it changed
  has none until the part is heard again — a gap beats a clock that lies (§12,
  2026-09-27 on spans).
- **The English waits for a press.** A corrected line keeps its old translation in the
  muted ink, with "This translation is from before your correction.", **Translate
  again**, and "Uses none of your credits" beside it, because a text costs none. The
  press is quoted and claimed through `Library.press` like every other, and buys only
  the corrected lines. Nothing else here spends; a language whose words a model reads
  has them read in the same press.
- **A part is a cut, not a copy.** Starting a part divides the text where the line is,
  as a heading would; no line moves and nothing is bought again. Only a cut you made can
  be joined: a part that opens at a heading is the text's own.
- **Kept across a rebuild.** `corrections.json` beside the text records each corrected
  line and each cut, and a build that reads the text again from its source — a recording
  growing by a part — puts them back.

What it does not change: the word's card, its note and its proposal; a library text;
and what a build of a new text does.

### Share > targum lands in Add — 2026-10-27

From the LingQ comparison the same day (targum-internal#532): LingQ's importer is the
thing its readers praise most, and Android's Share menu kept them reading through an
outage. targum had the Add box and a Telegram bot, and nothing in the Share menu. David
decided it starts now, before Launch.

- **A manifest, on Add alone.** A phone puts an app in its Share menu only once it is
  installed, and only an app with a manifest can be. So the "no manifest" of 2026-10-08
  gives way, as narrowly as it can: `/manifest.webmanifest` is linked from Add and from
  no other page, because on any page that links it the browser may put up its own bar
  asking to install. On Add that bar is held back too, and the page says it in one line
  under What works — "Install targum to send it links from any app's Share menu." — with
  **Install** beside it, shown only where the browser offers to install at all. Nothing
  asks anywhere else, and an iPhone, whose Safari has no share target, is shown nothing.
- **What is shared opens Add holding it, and nothing is pressed.** The share target posts
  to `/share`, which answers with Add: a link in `?source=`, the door the weekly's "Read
  the whole thing" already uses, so it survives a sign-in on the way; any other text
  after the `#`, which a browser never sends, so the reader's words reach us only when
  they press Upload. A link inside a line of text ("look at this https://…") is the
  link. The build still waits for Confirm on the priced card; nothing spends on a share.
- **The extension is the same door from a computer.** `extension/` is a Chrome extension
  (Manifest V3) with one press: it opens Add with the tab's address in `?source=`, or
  with the text the reader selected. It reads nothing else of the page, holds no key and
  spends nothing. It is not part of any page targum serves, so a reader still fetches
  nothing.

The icons the manifest names, `/app-icon-192.png` and `/app-icon-512.png`, are the brand
folder's full-bleed squares; the mark sits inside the area a launcher masks to a circle.
The page policy gains `manifest-src 'self'`.

### The back office flags sign-ups that might be fake — 2026-10-27

David wanted a way to tell which sign-ups are fake (targum-internal#544). Each address on
the waitlist and in Accounts can carry flags, said under it in ink-soft as plain reasons
with their count in ink: never confirmed after two days; confirmed within ten seconds of
asking; the same inbox as another address; a throwaway domain; one of five or more
sign-ups within ten minutes; let in and never signed in; signed in and nothing done;
mostly digits before the @. They are read only from what the store already holds: no
address or browser is kept for them, and the privacy notice does not change. A flag is a
reason to look, never a verdict, so nothing acts on one by itself.

Both lists take a **Possibly fake (2+)** box beside the search and a **Most flags**
order. A flagged row still waiting gets **Turn off**: its state becomes off so the door
never takes it, nothing is deleted and nobody is written to, and its row then says
"Turned off" with an **Undo** that puts back the state it had. An address turned off that
asks again is sent nothing. Leaving the list is still the reader's own, and no Undo
brings back somebody who left.

### The back office shows credits, and dollars beside them — 2026-10-27

David wanted to see each reader's credit use in the back office (targum-internal#543) and
said yes to money beside it. Accounts gain **Credits this month**, "32 of 480" over the
month's model spend in dollars, and can be ordered by it. Each address opens that
account's page at `?who=<id>`: this month and all time by kind (build, subscription,
voice, chat, gift), and the latest fifty jobs by day, kind, credits, cost and stage. A
conversation is counted in seconds. A gift is any job targum pays for, counted at what it
was quoted and never against the month. Never a title or a source (clause 3.14).

This is the one place outside `/plans` where money shows, and it is the operator's page,
not a reader's: a reader is still told costs in credits only.

### The back office pages its lists — 2026-10-27

David asked for the back office to scale to more users (targum-internal#542). Accounts
and the waitlist draw fifty rows at a time, each with a search box, an order and
**Previous** and **Next** under the table, as a plain GET form and links: the page still
carries no script for it, and the address says which page is open, so a reload lands
back on it. Accounts open newest first and can be ordered by last active, words,
texts or days; the waitlist keeps oldest first, the order the door lets people in, with
those let in still folded under **Let in (n)**, paged on their own. The last thirty days
draw the accounts on the open page. The headline's counts, Follow up, the weekly table
and How far readers get still count everybody; Follow up names the oldest fifty and says
how many more there are.

### Aramaic climbs from Onkelos to the daf — 2026-10-25

David, 2026-10-25, on ling-arc's research into taking a reader from no Aramaic to Onkelos
and the Gemara (`zero-to-gemara-2026-10-25`, in ling-arc's keep). **The climb comes first:**
Onkelos beside the verse the reader already knows, then the core grammar read through
Onkelos, then a bridge into the Talmud's own Aramaic, and only then the daf. The daf is the
top of the ladder, not the way in. Measured on the texts: only 36% of Berakhot's running
words are spelled the way Onkelos spells anything, and the hand table answers 22% of them,
so the bridge is a rung of its own and not a step to skip. David accepted every design
change the research asked for, and each is written here:

- **Aramaic gets a ladder, from our own counts.** It reverses "Aramaic gets no ladder"
  (2026-10-08, Your Progress, below), which stood because wordfreq has no Aramaic list and
  every text measured 0. The list is counted from our own public-domain shelf instead:
  Onkelos and Jonathan now, the Gemara when #192 lands, by the hand table's headword where
  it knows the word and by spelling where it does not. The rungs are the climb's own:
  Onkelos's narrative, the rest of Onkelos, the Talmud bridge, the daf. Each is said in
  everyday words, carries its share known, and opens its shelf, as every other language's
  rungs do. It is a ladder and not a level: no CEFR letter is shown, because the CEFR is
  tied to a language's everyday words and nobody has spoken this Aramaic for a thousand
  years ("A language with CEFR levels shows them", 2026-09-13, below). Until it is built,
  part 1 says how many Aramaic words are known, as it does today, and the line saying why
  there is no ladder goes the day the ladder comes.
  Until the bridge and the daf have texts of their own, the rungs are the Targum families
  the shelf holds, in the order the measure found: Onkelos, Jonathan on Joshua to Kings,
  Jonathan on the Torah, Jonathan on the Prophets, and the Targums of the Writings
  (builder-2, 2026-10-25, targum#936). The Talmud bridge and the daf join as rungs when
  their texts land (#192; Margolis, G12). Onkelos splits into its narrative and the rest
  when its passage rows exist.
- **The card draws Aramaic's Hebrew counterpart, from an alignment.** It reverses
  "Aramaic's Hebrew counterpart is not drawn" (Your Words, 2026-10-09, below). An Onkelos
  verse renders its Hebrew almost word for word (1.036 Aramaic words to a Hebrew one), and
  at least three words in ten share a visible stem with a word of their verse. That
  teaching move is the whole of the first rung: "this is the Hebrew word you already
  know". The reason the old rule gave still holds as the bar. A counterpart guessed from
  spelling would be a card that lies, so **it is drawn only from a build that aligns each
  Onkelos word with the Hebrew word it renders**, measured against a 300-verse gold that
  ling-arc reads by hand, with a floor in `evals/floors.json`. Where the alignment is
  unsure, the line is left off. The poems and the renderings of God (מימרא, קדם יי) are
  paraphrase, and are the first place a counterpart stays blank.
- **Aramaic has a hard-spot list.** The rule that "a language nobody here can read
  (Yiddish, Aramaic) has no list" ("A badge is a promise, checked", 2026-10-12, below) is
  dropped. Aramaic has a reader now. `stages.HARD_SPOTS["arc"]` takes the research's
  seven, ranked by how much each blocks a reader: the prefixed particles and ד־; emphatic,
  absolute and construct state; pronoun suffixes on nouns, prepositions and ית; the
  participle as present, with its enclitics and קא; the verb stems; abbreviations and
  roshei teivot; the argument terms and the move each makes. Each is covered as every
  language's spots are: computed per word, shown on a card or in a lens (next entry), and
  held to a floor against gold. For Daniel and Ezra the gold is Open Scriptures'
  morphology; for Onkelos and the Gemara it is read by hand by ling-arc. The list does
  not move the badge. Aramaic stays Experimental: Alpha still asks for a voice and a
  conversation, and Aramaic has neither: no conversation by decision (#284), and no
  voice, since no reading tradition has been chosen.
- **The daf has a section of its own**: "The daf is the Gemara, with its commentaries
  beside it", below.

### Aramaic's lenses — 2026-10-25

David, 2026-10-25, the same decision. Aramaic's hard spots are shown in five lenses, under
every rule of "Lenses wait for a second read" (2026-10-13): offered on a second read, one
lens at a time, a cue the first time and the count after, never remembered. Each lights
its words in the case lens's wash and dotted underline, and nothing else on the page. Where
a lens has more than one thing to show, it shows one at a time, chosen as the case lens
chooses its case, because colouring every class at once costs the reader the line. A key
for each is chosen when it is built, and none takes `c`, `r`, `w` or the retired `g`.

- **State.** One state at a time: emphatic (מלכא, מלכיא), absolute (מלך, מלכין) or
  construct (מלך, מלכי־). Read off Onkelos's pointing by rule, and off Open Scriptures'
  tags in Daniel and Ezra. The cue: "Each word lit is in the emphatic state." In Onkelos the
  emphatic still mostly means "the"; in the Gemara it no longer does, and the cue says so
  on a Gemara page.
- **Suffixes.** A pronoun suffix on a noun, a preposition or ית (עלוהי, קדמוהי, יתהון):
  the suffix is lit, and its stem is left plain. The cue: "Each ending lit says whose, or
  whom."
- **ד־ and ית.** The particle ד־ (of, which, that, because), and ית, which marks the object.
  The cue: "Each word lit starts with ד־: of, which, that or because." (Or, for ית, "Each
  word lit marks the object of its verb.")
- **Abbreviations written out.** Each rosh teivot or shortened word (א״ר, ת״ש, קמ״ל, אע״ג)
  is lit, and its full form is written beside it in the gloss's ink, while the print form
  stays as printed. Where the context does not decide between two expansions (ר״ש, ב״ה),
  both are written, and neither is chosen. The expansion comes from a hand table ling-arc
  writes from Mielziner's key (1894, public domain) and Berakhot's own counts. The card
  writes the same form out on a tap, without the lens.
- **The argument's moves.** One move at a time, from five: where a source is quoted (תנן,
  תניא, תנו רבנן, איתמר), a question (מאי, מהו, מאי טעמא, איבעיא להו), an objection
  (מיתיבי, והתניא, והאמר, קשיא), a resolution (אלא, הכי קאמר, לא קשיא), and a verdict
  (תיובתא, שמע מינה, תיקו, פשיטא, קא משמע לן). About sixty terms carry Berakhot's
  argument, in a hand table that ling-arc writes. On an unpunctuated page this lens is
  what stands in for the punctuation, so it shows the term and not the clause after it:
  saying where an objection ends is a reading, and the lens does not claim it. The card
  names the move for a tapped term too ("An objection: from a source").

### Aramaic is never written by a model — 2026-10-25

David, 2026-10-25. Nobody has written Jewish Aramaic as a living language for a thousand
years. A model writing it would make pastiche: Onkelos, the Bavli, Syriac and Biblical
Aramaic mixed into forms no text attests. And every line a learner reads is a form they
will expect to meet in the Talmud. This file already ruled the parallel case for biblical
Hebrew ("a model writing it graded to a ledger of biblical words would be pastiche on the
one shelf where every line must be right", "The front door is a question", 2026-09-06),
and #284 kept Aramaic out of talk on those grounds. This entry turns that habit into a rule
for every surface, scenes and graded texts included, since a scene is studied and a chat
line is passed over.

- **No Aramaic text for reading comes from a model:** no scene, no dialogue, no graded
  reader, no simplified sugya, no example sentence, and no conversation (#284 stands). A
  model does not point Aramaic either. Onkelos keeps the pointing its edition came with
  (`sefaria.ONKELOS`, never re-pointed), and the Gemara is shown as it was printed.
- **Grading is done by choosing and by editing, never by writing.** Real Onkelos verses
  and real Gemara passages are ranked by how much of them a reader knows, and the easiest
  real lines come first. Writing out an abbreviation, or cutting a sugya at the end of its
  first exchange, is an honest edit of a real text, and the page shows the edit the way
  the reader shows any rendering. Margolis's chrestomathy (1910, public domain) is a
  graded reader a scholar already made, and it goes on the shelf as written.
- **What a model may do around the Aramaic, and who checks it.** It reads a scan: the
  Vilna OCR of #192 transcribes what was printed, with a second read and a person on every
  word where the reads disagree. It drafts an English gloss from Jastrow and three real
  lines, and ling-arc reads every entry against the lines before it ships. It drafts a
  practice's options and its explanation, which a person checks against a paradigm
  written by hand. And it translates into the reader's language, as the pipeline does for
  every text. None of these puts an Aramaic word on the page that a text did not already
  have.

### The daf is the Gemara, with its commentaries beside it — 2026-10-25

David, 2026-10-25, for the daf laid out (#194), which until today had no section here,
for the desk or for a phone. It is built after the climb's first rungs, as decided above,
and its Gemara waits on #192. What is settled is written here. The rest is design's to
draw, and design runs the §14 bar at both widths on the first build, before it ships.

- **The amud is exact before anything else.** Daf Yomi is learned together, and a
  learner following a shiur must be on the room's amud. Every block carries its daf and
  amud, the amud is named where it begins (2a, 2b), and its boundaries are checked against
  an independent source, never against the OCR's own guess. Line-for-line fidelity to
  the Vilna page is not asked for. A wrong line break costs a learner nothing, and the
  daf is not a facsimile.
- **The desk is three regions, the way the printed page has them.** The Mishnah and the
  Gemara run down the centre in reading order. Rashi is in the inner margin and Tosafot
  in the outer one, each beside the passage it comments on (by the anchor its text
  carries), not where it falls on the printed page. The commentaries are in Hebrew, and
  read as Hebrew.
- **The Mishnah reads apart from the Gemara without a legend, and not by colour alone.**
  Each opens with its print head, מתני׳ or גמ׳, set larger at the start of its first line,
  as the Vilna page sets it, with space above the Mishnah and below it.
- **On a phone the Gemara is the spine.** One column, the centre's text. A passage that
  Rashi or Tosafot comment on ends with a quiet mark, and a press opens that passage's
  commentary in a sheet over the page ("A word's card covers the page on a phone; it does
  not move it", 2026-09-03), where every word can still be tapped. Every word on the daf
  can be reached on a phone. This is designed for a phone and not cut down from the desk,
  because most learning happens on one.
- **One page, two cards, no switch.** A Gemara word opens the Aramaic card. A Mishnah,
  Rashi or Tosafot word opens the Hebrew card, and so does Hebrew inside the Gemara: a
  verse matched to its source, and a baraita where its ends are sure. Nothing on the page
  says which mode it is in.
- **The Gemara is unpointed**, as it was printed ("Aramaic is never written by a model",
  above). The lenses above are how a learner is helped through an unpunctuated page.
- **It fetches nothing**, like every reader. Today's daf and the cycle are #196, and
  tractates past Berakhot are later.

### An older Hebrew says which it is — 2026-10-25

David, 2026-10-25, on content's count of the Hebrew shelf by era (159 revival texts, a
third of everything outside the scenes, every one from Project Ben-Yehuda): **label only.**
Revival, rabbinic and medieval Hebrew stay mixed into the Library and the arrival, with no
door of their own and nothing hidden, and each says which Hebrew it is wherever it shows.

- **The label is the register and the decade**: «Revival-era Hebrew, 1890s», «Rabbinic
  Hebrew», «Medieval Hebrew, 1160s». The register is the catalogue's own field ("Which
  Hebrew is five answers, not two", 2026-09-01); the decade is read off the year in the
  byline, where the row has one, and left off where it has none. The Tanakh carries no
  label: its map, its face and its name already say what it is. Modern Hebrew carries
  none, and neither does any other language.
- **Everywhere the text shows**: the card on a Library shelf, under its kind; the row in
  See all, in the line that says what it is and whose, and on a phone beside its length;
  the text's public page, under the byline; its contents page; the top of the reader,
  which is where the arrival lands somebody; and the rows the connector's `find_text` and
  `suggest_next` return (`era`, which a host repeats, and `era_of`, which the text card
  says in the page's language). In ink, not the kind's grey, so it is read.
- **Nothing else moves.** The shelves, the arrival's subjects (Hebrew's Stories and novels
  is still answered by revival texts, now labelled) and what `find_text` returns are as
  they were. Only the label is added.
- A reader built before this carries the label from its next render; the contents page,
  the public page, the Library and the connector say it from the deploy.

### The floors count modern Hebrew — 2026-10-25

David, 2026-10-25, the same decision. The stage standard's shelf floors ("A badge is a
promise, checked") read the **modern ladder only**: modern Hebrew, and every other
language, whose rows carry no register. Hebrew's Tanakh is counted as a row of its own;
revival, rabbinic and medieval Hebrew are counted and printed by `targum stages` but held
to no floor. The weekly's three editions are modern Hebrew and count on the ladder, once
`targum stages --measure` can place them from their builds.

Counted that way, Hebrew's B1 is 53 texts against a floor of 90 (A1 114, A2 96, B2+ 90;
recordings clear at every level). Before, it was 155, of which 48 were revival and 54 the
Tanakh. So Hebrew's Beta is **kept**, in `stages.KEPT` with this entry's name, from
2026-10-25 and reviewed by 2026-12-31: the test prints what it owes on every run, and the
entry comes out when the first generated modern B1 tranche lands and B1 clears 90.

**2026-11-16.** The box's measure (`evals/shelf.json`, measured on the box) shows modern
B1 clear at 177 texts and 80 recordings, and the gap moved to A2, at 80 texts of 90. The
kept Beta now stands on A2, with the same review date, 2026-12-31, and the entry comes out
when A2 clears 90.

### What a first tap does not need waits after the faces — 2026-10-24

David, 2026-10-21, after accepting Ki Tavo's sixth aliyah at 1.74 s (targum-internal#503).

- **The rest of the reader is its own file, after the faces.** The lenses and the case
  lens, export and the Anki deck, shnayim mikra, the bar's panels and the keys card, full
  screen, the keyboard and keeping a phrase are in `reader-rest.js`. A word answers once
  `reader.js` has run, and the rest joins about half a second after the first tap could
  be answered. A press on the bar before then does nothing, and a walk in progress is
  laid out again, in place, when it comes. Readers still fetch nothing: the file is in
  the page, later.
- **The conjugation tables and a text's renames ride with the commentaries.** The card
  draws a verb's fold from the first tap and fills it when the tables arrive. Renames are
  carried across once per browser, so they wait too, and a mark they move is drawn when
  they come.
- **The page measures once while it is set up.**
- Measured on the page as shipped, with its recordings, across builder's and qa's runs:
  Ki Tavo's sixth 1.77 s → 1.44–1.53 s, Bereshit's first 1.39 s → 1.19–1.22 s. The
  longest aliyah is still at the second and a half, not under it.

### The signed-out Library wears the landing's desk look — 2026-10-24

David, 2026-10-24 (targum-internal#519). The signed-out Library wears the landing's desk
look (ground, face, sans titles) so the public front reads as one place. It takes the
front door's bar, ground, cards and Source Sans 3, with its titles in the sans at 600 as
the landing sets them, not the desk page's serif title (2026-10-09). The text and legal
pages keep their sheet, in the chrome's face.

### A first visit wears the platform's face for a moment — 2026-10-23

David, 2026-10-23 (targum-internal#484, targum#920). A desk page sent whole (a first
visit, or the first after a deploy changes the files) no longer carries its faces in
place. They wait in an inert template and go on at `load`, and on the Library once its
shelf is drawn. Until then the chrome and the Hebrew are set in the platform's face, then
they swap in place. This is the reader's 2026-10-21 trade made on the desk: 67 kB gzipped
stood in front of every desk page's script and of the Library's shelf. A page that names
its files, which is every later visit, keeps its faces in the head as before. Readers are
unchanged.

- **How.** `first_visit` puts the face `<link>`s in `<template id="late-faces">`, which
  nothing fetches, and `warm.js` moves them into the head. A page that names an event in
  `TARGUM_FACES_AFTER` (the Library, `targum:drawn`) waits for it, and never longer than
  3 s after `load`.
- **Measured** with `scripts/measure_pages.py`: every desk page's first paint went from
  about 0.7 s to 0.4 s on the phone profile.

### The connector hands a host the text's own lines — 2026-10-23

David, 2026-10-23. In qa-claude's live check of 399ceeea (targum-internal#527, on #473),
Claude was asked to read the first chapter of Genesis with the reader and said it was
"locating the opening verse of Genesis from memory". No connector tool returned a text's
words, so a host that was told to read with the reader had only its memory to read from.

- **`open_library_text` serves a text's lines, eight at a time** (`LINES_AT_ONCE`, paged
  with `from_line`), pointed where the text was built with vowels, beside one note: "Read
  from `lines`, never from memory." A host reads targum's text, never its memory of one.
  The read-with-me prompt asks for the same in the reader's words, and still names no
  tool.
- **Whose lines a caller may read.** A reader's own copy is read only where they shared
  their record (`Ctx.sees_record`). The shared shelf and the portions kept for everybody
  are read for anyone, as they open for anyone.
- **It sits beside `sentences_with`,** which already sent a host sentences from the same
  shelves, found by a word. This sends them in order. It opens no shelf that was closed.
- **It spends nothing.** Reading a text that is already built is free, and a text not yet
  built has no lines: getting it ready is still a press on targum's own page.

### A series page's picture is a file of ours — 2026-10-22

Page speed (targum-internal#484, qa-claude's audit of 2026-10-22): /parasha was the one
page whose first paint came late, 1.40 s on the phone profile, because the scroll's
photograph rode in the page as a `data:` URI inside a `<style>`, 151 kB of a 305 kB page,
and a stylesheet holds the first paint until all of it has arrived.

- **The picture a series page wears is served from this origin** as
  `/assets/<name>.<hash>.jpg` (`picture_address`, `render/builder.py`), kept for a year
  like the desk's files and named by its bytes. That is the scroll on /parasha and each
  cycle's manuscript on the daily pages. The page still names it once, in one rule, for
  every tile that wears it.
- **What it does not overturn:** a reader still fetches nothing, and nothing on any page
  is fetched from anybody else's origin. The series pages keep their stylesheets, scripts
  and faces inline as "A desk page loads its files once and keeps them" says; only the
  photograph moved. `img-src` already allowed `'self'`.

### The Library asks for its shelf — 2026-10-22

Page speed (targum-internal#484, qa-claude's audit of 2026-10-22): the Library as a first
page was 2.78 s on the phone profile against §14's 1.5 s. A first visit is sent the desk
page whole (2026-10-19), and whole it carried the shelf inside it: 303 kB gzipped of a
479 kB page, all of it in front of the first card.

- **The shelf is JSON files, one per language** (`shelf_files` in `render/builder.py`):
  `/assets/catalogue.<hash>.json` holds what every shelf needs (the collections and the
  sets; every row's id in the catalogue's order moved to a file of its own on
  2026-10-23, below), and `/assets/catalogue-<code>.<hash>.json`
  each language's rows, each carrying its `place` in that order. A row in two languages
  is in both files. Hebrew's file carries the Aramaic door's rows too, because they stand
  on the Hebrew shelf. Each file is named by what it says and kept a year like the desk's
  files. The page names them in one line, `TARGUM_SHELF_FILES`, and never carries them,
  whole or not.
- **`library.js` asks for the common file and the language it is likely to open on**
  (the one the reader last chose, else the account's, else Hebrew), beside `/readers`,
  `/jobs` and `/portions`, so they cost no extra round trip. The server names the
  account's language and what it learns in the page for a signed-in reader
  (`TARGUM_ACCOUNT`), so a browser that has never been told them does not pay for
  Hebrew's file before an Italian or Russian reader's own. It asks for another language's file only
  when the reader moves to that language, and draws it once it has arrived. Measured
  moving the shelf alone, with no split, gave nothing: the first card still waited for all
  270 kB. Hebrew's half is what bought the time.
- **A shelf that does not arrive is the Library's could-not-open card**, with Try again,
  as a lost shelf script already was. The 2026-10-19 entry chose a script to avoid this
  state; it is handled the way the other three answers are.
- **A move to a language whose file does not arrive keeps the page as it is.** The shelf
  on the page stays, and so does the language the reader is in, on the menu and in what
  is kept, until the other language's rows are in. One quiet line says why: offline,
  "Italian opens when you're back online.", and it opens by itself when the connection is
  back; otherwise "We couldn't open Italian." with Try again.
- **Offline is otherwise unchanged.** The worker never kept the Library. A Library opened
  offline says so and points at Saved, before and after.
- **Asked from the head, and less of it in front of the first card** (David, 2026-10-23;
  targum#920). The Library was still 2.08 s, and 2.31 s in Russian, because the shelf was
  asked only once the whole page had arrived. `library-early.js` now asks for the shelf,
  `/readers`, `/jobs` and `/portions` from the page's head, making the same choice of
  language, and `library.js` takes each answer once from `TARGUM_SHELF_ASKED`. A row's
  blurbs are a file per page language (`catalogue-<code>-en`, and `catalogue-<code>-ru`
  with the English for the rows it has none for), so an English page no longer takes the
  Russian ones. The catalogue's order (`"order"`), what a Build press sends
  (`catalogue-<code>-build`, which a press that comes first waits for) and the English a
  Russian page searches are asked after the first draw. `""` no longer carries `ids`.
  The Library is now 1.36 s, and 1.48 s in Russian.

### Russian wears Alpha while its read-through is done — 2026-10-21

David, 2026-10-21: Russian's badge in the language menu says Alpha, to match what its card
already says. By the facts (`stages.facts("ru")`) Russian is short of Alpha by one thing
only, the read-through of ten texts on record; every hard spot is covered, the shelf is
measured and the known issues are listed (targum#798). So Alpha is **kept**, by decision,
in `stages.KEPT` with this entry's name, dated 2026-10-21 and reviewed by 2026-11-30: the
test prints what it still owes on every run, and past the review date it fails until the
read-through is on record (and the entry comes out) or this line is renewed with a new
date.

Renewed 2026-12-01 to **2026-12-31**: the refocus on Jewish studies (targum-internal#760)
hides Russian as a language to learn, so its read-through is not this month's work. The
badge is reviewed again when the card that hides it (#760, child 2) lands.

### The scale reads by name and colour — 2026-10-21

A beta reader, 2026-10-21, on the word card's 1 · 2 · 3 · known: "for rating how you know
the word do it by colour. It was a bit confusing for me." The numbers read as a score, and
the stage's name sat small under the control, where "Just met" was read as "just me"
(targum-internal#499). David approved this on the same day; ling-en wrote the names.

- **Each segment says its stage by name, on its own step of the ramp.** New, Learning,
  Almost, Known, in place of 1, 2, 3, known, at every width: measured, the four short
  names fit the card's row on a phone and at a desk, where today's full names did not.
  Every segment wears its step at rest as a wash (`--step-1` … `--step-3`, and leaf for
  Known), so the colours are learnt from the names.
- **The one a word is on is filled with its step and ringed in ink**, so which one is
  pressed never rests on colour alone (§4).
- **The full forms are where there is a line to spare**: New to you, Still learning,
  Almost known, Known — the legend under the control, the Your Words tabs and Status
  column, Your Progress, the command palette, the keys help and the spoken line. The
  segment's title and label for a screen reader are the full form. With no stage yet the
  legend asks "How well do you know it?".
- The keys stay 1, 2, 3, 4 and k. "To work on" stays the name for steps 1 to 3 together.

### The Anki deck carries each word's sound — 2026-10-21

A beta reader, 2026-10-21: "I love the export to anki … but it doesn't export the sound."
(targum-internal#496). David chose the same day:

- **The deck is an `.apkg` the server builds**, in place of the text file the browser
  wrote. A text import cannot bring media into Anki. The words are the account's own:
  the page sends the stages and the words on screen (search and filters and all) and
  the back of each card as it draws it, and the server keeps only the words the account
  saves, so nothing but a saved word is ever said; the back is escaped. The
  note is the same as before: the word, its meaning, the level as a tag. A note keeps its
  id across exports, so importing again updates it.
- **Every word gets its sound, made where it has none**, the way a Hear press makes one
  ("A word said from its card is on targum"): one `gift` job through `Library.claim_turn`
  for the export, held to the box ceiling, settled to the seconds made, each clip kept by
  what was said, under `/say-word`'s own guard and never past the claim. **At most 5,000
  new sounds a reader a month, across exports**, so exporting again spends nothing past
  it; a clip already made costs nothing. A word past the cap, or one the voice cannot say,
  goes in the deck silent.
- **The reader is told plainly while it is made**: "Making the sounds: 120 of 400 words.
  Keep this page open." and then "Your deck is ready" with how many have no sound, and
  why: the month's sounds are used, the voice refused, or the deck reached the sounds
  set aside for it.
  Where the server cannot make it, the text file comes as before, and the line says it
  has no sound. Exports are only offered signed in, so there is always a server to ask.
- The reader's own Anki button, inside a text, is unchanged: it is a file the reader
  carries offline.

### Your Words says each word, as its card does — 2026-10-21

A beta reader, 2026-10-21, on Your Words' word column: "And be able to play the sounds
here too." (targum-internal#498)

- **Every row carries Hear**, the reader card's triangle, after the copy in the word's own
  cell, and so does the word's card on the page. A press says the word: the same
  `/say-word` clip as the reader's card where no recording covers the word, on the rails
  of "A word said from its card is on targum" (2026-10-07). targum pays, and the clip is
  kept by the word, so it is made once.
- **This page still buys nothing for a line.** "Your Words is one table and a practice
  card" left the practice card without a ▶ because a line is a voice bought per line. A
  word is not a line, and its sound was already the card's gift. Phrases and corrected
  lines are not said here.
- **Only where the voice reads the language** (Hebrew, French, Russian, Italian) and a
  server is behind the page. Anywhere else the row has no button.

### "Met in" opens the text at the word — 2026-10-21

A beta reader, 2026-10-21, on Your Words' "Met in" column: "link the full text here so
when looking at the word, I can find it immediately in the conversation/dialogue etc.
Gives me context and context is king." (targum-internal#497)

- **The count is a press.** "2 texts" in the column, and "met in 2 texts" under the word
  on a phone, is a teal text button. It opens a short list under the row: the texts the
  word was met in, finished latest first, each its title and its part, eight at most and
  then "And 3 more texts." A second press folds it. One list is open at a time, and the
  row's own press still opens the word's card.
- **Each text opens at the word.** The link is the reader's page for that part at the
  line the word first came round in (`#<sentence>`), with `?met=` naming the word. The
  reader marks that word's first time round in the line with the practice card's mark, a
  teal wash inside a teal ring, so it reads as "this one" without resting on colour.
- **Nothing spends and nothing is fetched from anywhere else.** `/account/met` reads the
  same meetings the column counts, off builds already on the machine, and is asked on the
  first press for a word, never with the page.

### The reading face may arrive just after the first paint — 2026-10-21

David, 2026-10-21, on the portion's first tap (targum-internal#409): a portion page on a
phone made a word wait for everything before `reader.js`, and on Ki Tavo's sixth aliyah
that was 2.3 seconds.

- **The two faces come after `reader.js`, on every reader.** The Hebrew face and the
  chrome's face are about sixty kilobytes the page took before a word could answer. The
  first frame may set its letters in the platform's face for a moment, which on a short
  page is too brief to see; `reader.js` lays the page out again, in place, when they
  load, so nothing the reader is looking at moves under a tap. Readers still fetch
  nothing: the faces are in the page, later.
- **The commentaries' words come after it too.** Rashi's and Rashi in English's lines
  are in the markup from the first paint; their data (the words to tap, their tables)
  rides in a second block after `reader.js`, and their words answer once it has
  arrived. The rendering drawn in the column and Onkelos, which the verse walk and
  practice ask for as the page opens, stay in the first.
- **So does the player.** `player.js` comes after `reader.js` and runs itself on arrival
  when the reader got there first, so it starts where it always did relative to
  everything else.
- **Measured, not guessed, on the page as shipped, with its recordings.**
  `scripts/measure_tap.py` times the first working tap on slow 4G with a 4x slower CPU:
  Bereshit's first aliyah 2.14 s → 1.39 s, its third 1.91 s → 1.34 s, Nasso's fourth
  2.26 s → 1.58 s, Ki Tavo's sixth, the longest, 2.30 s → 1.74 s. The longest aliyot are
  still over a second and a half: what is left in front of a tap is `reader.js` itself
  (71 kB gzipped, about a third of a second to run on that phone) and the page's own
  text, which a later slice has to split.

### A reader carries only what its text uses, and a missing part opens the first — 2026-10-20

David, 2026-10-20, on the reader's finish (targum-internal#464): readers still fetch
nothing, so the first tap is bought by trimming what one reader carries.

- **The player is its own file, carried only by a text with a recording.** Its closure
  (the recording, the film, Beside and Theatre, the transcript that follows) waited for
  `speech.audio` and returned at once without it, and every reader carried it anyway.
  `player.js` stands before `reader.js` and only defines `targumPlayer`, which
  `reader.js` runs where the closure stood, so nothing starts in another order. A reader
  with a film or a recording carries it whole, saved or opened off a disk.
- **What a first tap does not need is read after `reader.js`.** A word answers once
  `reader.js` has run, and a page runs its scripts in order as they arrive, so the
  faults, saving for offline, the playlist menu and the closures that stood at the foot of
  `reader.js` (now `reader-after.js`) come after it.
- **The stylesheet is not split.** The film's, the listening view's, the portion's and the
  post's rules came to about 4 kB gzipped, interleaved with rules every reader uses.
- **A part the text does not have opens its first part.** `sec-0042.html` of a four-part
  text answered the site's 404. It is sent on to the first part with `gone=42`, and the
  page says "Part 42 isn't in this text, so we opened the first part." on the line a
  finished part lands on, then takes `gone` off the address.

### A first visit gets the page whole — 2026-10-19

David, 2026-10-19, on the cost the entry below left open: a device's first visit to a desk
page had become 0.4 s slower, because thirty files arriving together then ran one after
another. He chose a cookie that says the files are kept, with the privacy notice changed
first (clause 3.13, dated 19 October 2026).

- **A desk page has two forms, and the browser decides which it gets.** A browser whose
  `targum_kept` cookie names the current set of files gets the page that names them by
  address. Any other gets the page whole, every file inside it as before 2026-10-18, so
  nothing on it waits for a file. That covers a browser with no cookie, and one whose
  cookie names a set from before the last change. The page varies with the cookie and
  says so (`Vary: Cookie`), and stays `no-store`, so no cache can hand one browser the
  other's form. Each form's policy is read off it as sent: the whole one names its blocks
  by hash and has no `'self'` for scripts or styles. The other gains `'self'` as the entry
  below describes.
- **The whole page fetches the files once it is up** (`warm.js`, inline on that form
  only). It waits for `load` and 1.5 s more, then asks for three at a time at low
  priority, never ahead of anything the page itself asks for. It fetches this page's files
  first and then the desk's others, the Library's shelf among them. The last fetch is
  `/assets/kept?set=…`, which gives the cookie. So the cookie is given only once every
  file has arrived. A page left before then gives none, and the next page is sent whole
  and tries again. A fetch that fails stops it, for the same reason. Off a disk it does
  nothing.
- **The cookie identifies nobody.** Its value is the set's hash, the same for every
  visitor to the same build, signed in or not. It is `HttpOnly`, `SameSite=Lax`, `Path=/`,
  `Secure` where the site is https, and lasts a year. No record of it is kept. A deploy
  that changes any file changes the set, so the next visit is whole again and fetches the
  new files.
- **The Library's shelf is a file of its own.** The catalogue, its collections and its
  sets were written into the page, 1.8 MB of it. They are now
  `/assets/catalogue.<hash>.js`, named by what they say and kept like the rest. It is a
  classic script just before `library.js`, so the page has the shelf where it had it,
  with no new state to wait in or fail. It is a script rather than JSON for that reason:
  `library.js` reads it on its first lines, as it always did. On a whole page it is
  inside the page again. *Superseded 2026-10-22, see "The Library asks for its shelf":
  on a whole page that was 303 kB in front of the first card.*

Measured on the same phone profile through an HTTP/2 front, against #820:

- home's first visit: 1.93 s → 1.54 s, which is 1.53 s before any of this;
- home again: 0.61 s → 0.71 s, once the warm-up has finished, about six seconds after
  the first page loads;
- Library after home: 2.27 s → 0.56 s;
- the Library as the first page: 3.05 s → 2.71 s.

### A desk page loads its files once and keeps them — 2026-10-18

David, 2026-10-18 (targum-internal#484, found by the #463 home pass). Every page carried
every stylesheet and script inline, which is what lets a reader open off a disk and fetch
nothing. The desk paid for that rule without needing it. Home was 712 kB, 201 kB gzipped,
nearly all of it the same files Library and Progress carry again, and nothing was kept
between pages. So on §14's phone profile every desk page paid for its files again.

- **A desk page names its files by address.** Its stylesheets, its scripts and its faces
  are served from this origin as `/assets/<name>.<hash>.<ext>`, with `Cache-Control:
  public, max-age=31536000, immutable`. The hash is of the bytes served, so a changed file
  is a new address and nothing stale is ever kept. An address `serve` does not hold, an
  old hash included, is a 404. The files are read and hashed once at start-up and answered
  from memory, gzipped like a page. Home is now 21 kB, 7 kB gzipped.
- **The scripts run as they did.** Each is a classic script where the inline one stood,
  not `defer` and not `async`, so the order a page's scripts run in has not moved, and
  the small inline blocks between them (the key, the stages, the strings) still run where
  they are written. `strings.js` stays inline beside the strings it reads. So does every
  page's TARGUM_STRINGS, because it is said in the page's language, along with the rest
  of a page's own data. A key a linked script calls still rides in the page's strings.
- **The faces are files too.** Each face is `@font-face` with the font inside it as a
  `data:` URI, now in a stylesheet of its own, so `font-src` is still `data:`.
- **The policy gains `'self'` for scripts and styles, and only on a page that names a
  file under `/assets/`.** It is read off the page as written, like the frames. Inline
  blocks are still named by hash on every page, and nothing is `'unsafe-inline'`.
  `default-src 'none'`, `frame-ancestors 'none'` and `form-action 'self'` are unchanged.
- **The desk is a list, and a page not on it inlines** (`DESK_PAGES` in
  `render/builder.py`). It is home and the lists, Library, the Tanakh map, Progress,
  Upload, the conversation (framed or not), the arrival, your account, playlists,
  subscriptions, plans, the connector's confirm pages and its signed-in /connect, sign-in,
  and the 404.

What it does not overturn: *readers must fetch nothing*. A reader, a contents page, a
built index, the shelf and a text's public page, the weekly and the series pages, a print,
a card in a host's frame, the front door and every page in front of it still carry their
files inline, and `test_render.py` holds a reader to that unchanged. **Saved on this
device stays inline too.** It is the one desk page the worker keeps for offline, and its
saved copy must open with nothing else in the cache.

What it cost: a device's first visit pays a little more. Over HTTP/2, home's thirty files
arrive together and then run one after another, where inline they ran while the page was
still arriving. Measured on the phone profile through an HTTP/2 front: home's first visit
1.53 s → 1.94 s, home again 1.50 s → 0.62 s, Library after home 2.72 s → 2.30 s. After a
deploy, only a file that changed is fetched again. *Answered the next day: a first visit
gets the page whole (the entry above).*

### On a phone, EN · RU is a row of the account's sheet — 2026-10-18

David, 2026-10-18, after the home finish pass (targum-internal#463). In the phone bar EN
and RU were 44px tall but 28px wide, short of §8. Widening them pushed the Russian bar
32px off a 390px screen, and the bar has nothing left to give up.

- **Under 40rem the bar leaves them out** and the account's sheet carries them: a row
  that names the choice ("Interface language") with the two keys at its end, each 44px
  across and up, above Your account. The same readers see it as saw the bar's, and a
  press does what the bar's did.
- **At a desk nothing moves.** The bar keeps EN · RU beside the language menu, and the
  sheet draws no row.
- **The pages in front of the door keep their own.** The front door, its foot, the
  connector's page and the arrival draw EN / RU as links in their own bars, which a
  phone still reaches; this changes only the desk's bar.

This departs from "Russian has a switch in the bar" (2026-10-12) on a phone only.

### Tell us is a row in the menu and a press on every fault — 2026-10-18

*(2026-11-17, David: the reader-facing name is now "Send feedback", «Отправить отзыв» in
Russian, on the account menu's row, the box's title, the reader's ⋯ row and every fault
panel's press: one key, `fault.tell-us`. "Tell us" stays the surface's name in code,
routes, the back office and this entry. The Privacy Notice still says "Tell us"; its
wording is David's to change.)*

Batch one is in, and what they find is the backlog (David, 2026-10-14); until this the
only way to say something went wrong was an email nobody would write. targum-internal#456
and #457, built together because they answer one question from two sides: what a reader
meets, said by the reader and said by the page.

- **Tell us opens one box.** A title, one field, Send in the primary and Cancel as text,
  then "Thanks for telling us. We read every message." It is a floating panel, so it
  takes the sheet's corner and the floating shadow, over the shared scrim. The field is
  the reading size, so a phone does not zoom into it, and it stands `dir="auto"`, so a
  message in Hebrew runs right to left from its first letter. What is sent with it is
  the page's path, the window's size, the page's language and the build; the account
  comes from the session. No picture of the page in this first version (David, the same
  day): a screenshot is a copy of whatever the reader was reading, and the notice would
  have to say so.
- **It is reached from three places.** A fourth row in the account menu, between Saved
  on this device and Sign out, which departs from "three rows" (2026-10-09) on purpose:
  it is the one row that is not navigation, and nowhere else carries it. Then a Tell us
  text press on every fault panel (`fault.js`), except the out-of-credits one, which is
  not a fault; and the page for an address with nothing at it, beside Go to the library,
  for anybody signed in. A stranger is not offered it, since there is no account to
  answer.
- **The back office holds these words.** Its rule was "no words, no texts, no notes",
  and a message to us is words a reader wrote. It is the one exception, and it is said
  in `backoffice.py` and at the foot of the page: a message addressed to the operator,
  shown to the operator, is what the reader asked for. Each is listed under People with
  a state, open, fixed, won't or asked, which only an admin can change. A closed one is
  deleted a year after it closed, and every one goes with its account.
- **A page that breaks says so itself.** `report.js` runs before every page's other
  scripts and posts an uncaught error, an unheard refusal or a 5xx from targum to
  `/errors`, with the message, the first frames of our script, the path and the build:
  never the text on the page, never a query, never a cookie. It does nothing off a disk.
  Operations counts them by message and page, and five of one message in an hour mails
  the operator once a day at most.

The privacy notice changed first: clause 3.14 is both, and the schedule keeps a message
twelve months after it closes and a fault report thirty days.

### "With" is not "people" — 2026-10-13

David, 2026-10-13 (known issues 1.21). A handful of unpointed spellings stand for a
grammatical word and another word on nearly every modern page, and the meaning was filed
under the spelling: עם, "with", read "people; nation" on 96 of the shelf's modern texts.
Those spellings are now filed by part of speech, the way a verb has been since 2026-09-08
(עם as preposition and as noun, את as the object marker and as "you", אל as "to", "God"
and "don't", עד, תחת). A closed list (`models.SPLIT_BY_POS`), because a mark on every
preposition would buy every preposition's meaning again for nothing. The key is computed,
so no text is annotated again; a reader is re-rendered and the new keys are bought, for
cents. The card shows the word as before: the mark is a key, never a label.

### A practice for every hard spot — 2026-10-13

David, 2026-10-13 (targum-internal#440, #439), the Beta criterion of "A badge is a
promise, checked" (2026-10-12, below), built on the research in targum-internal
`research/hard-spots-2026-10-11`.

- **Grammar is the third tab beside Words and Phrases** (`/grammar`). It lists the
  language's hard spots, each with how often it was met ("Met in 9 lines across 2
  texts"), and a round on one of them in the practice card's frame beside the list.
- **A round is a worked example and five items.** Each item is one word marked in a line
  the reader read to its end, a question, and two answers: the right one and the one
  learners confuse it with (pa'al against pi'el, he against I, bound against free).
  Once one is chosen, the right one is said ("It's past · he here."), then the clause
  that decided it, then one real line where the other answer is right. Never a paragraph,
  never a paradigm.
- **Nothing is scored on the page.** No percentage, no streak, no count of right
  answers. The answers go to the server only to choose the next round: its lines (a line
  is never asked about twice), its kind (above 85% of the last twenty, items whose wrong
  answer is the confusable one; below 60%, the further-off ones), and its day (a step up
  the ramp for a round mostly right, a step down otherwise; one day, then three, seven,
  fourteen, thirty).
- **A spot is offered once it has been met in six lines across two texts.** The count
  is the encounter ledger, and it is derived, not kept: lines in sections the reader
  finished, which is what "met" means everywhere else ("Met" means a section you
  finished, 2026-09-28). This departs from #439's "a line read to its end, or a word
  tapped", counted in the browser and synced: finishing a section is reading its lines
  to their end, and a derived count needs no new record to export or forget.
- **Governed prepositions and *et* are practised with a lens, not a question.** The
  research found this spot immune to feedback, so a question with a right answer is the
  wrong tool; the lens (#439) is its practice, and the register says so when it lands.
  Until then the stage table names it as owed.
- **Stress is asked only where the text placed it.** A Masoretic accent or phonikud's own
  mark, never phonikud's last-syllable default, which is wrong on a quarter of modern
  words (known issues 2.2). That keeps the right answer right. Playing the word from a
  recording beside it is not built yet.
- Items are read off the annotation already built and cached beside it as
  `practice.json`; nothing is fetched and nothing spends. Where the reader is with each
  spot is the `practised` table: theirs, exported and forgotten with the account.

### Lenses wait for a second read — 2026-10-13

David, 2026-10-13 (targum-internal#439), from the research in targum-internal
`research/hard-spots-2026-10-11` ("Six understood encounters gate a lens"): lighting a
feature buys a little form (d = 0.22 to 0.54) at a cost to comprehension (d = −0.26), and
only teaches with a line saying what to look at. This amends "One case at a time" (the
Russian case lens, targum-internal#261), which was already on demand.

- **No lens on a first read.** A lens's row in Aa is hidden until this part is finished
  or the text is opened again; its key (`c` for a case, `r` for prepositions, `w` for word
  order; `g` stays retired) does nothing until then.
- **One lens at a time.** Turning one on turns the other off.
- **A cue the first time.** The first time a lens is turned on on a page it says what it
  lights ("Each verb lit takes the preposition lit beside it, in this line."), and after
  that its count, as the case lens always did.
- **Never remembered.** A lens is off when the page is opened, as the case lens was.
- **The prepositions lens** lights a verb that takes a preposition here and that
  preposition's word, or the word it is written onto, in the case lens's wash and dotted
  underline ("Governed prepositions on the card", below). It is governed prepositions'
  practice: the research found that spot immune to feedback ("A practice for every hard
  spot", above).

### Subjects after their verb, on a lens — 2026-10-13

David, 2026-10-13, closing Russian's word-order hard spot under "A badge is a promise,
checked" (2026-10-12, below), as a lens: the research (targum-internal,
`research/hard-spots-2026-10-11`) ranks word order among the spots feedback does not fix.
Russian says who did it with the ending, so *Книгу написал Толстой* is Tolstoy writing the
book, and an English reader who takes the first noun for the subject reads it backwards.

- **One feature: a subject that comes after its verb.** The word-order lens lights it in
  the case lens's wash and dotted underline, and lights nothing else: not the verb, not
  an object placed first. The cue the first time is "Each word lit is the subject of a
  verb before it."; after that, the count.
- **Russian pages only, on `w`**, under every rule of "Lenses wait for a second read"
  (above): offered on a second read, one lens at a time, never remembered.
- **Read off the stored grammar, not a parse** (`annotate/word_order.py`): a nominative
  noun or pronoun after a finite verb it agrees with, in the same clause, with no agreeing
  nominative before the verb. The case is already settled by the parse where the ending
  cannot say it, so nothing is read again and no Russian text is re-annotated.
- **Precision over recall, measured.** On all 8,906 SynTagRus dev sentences it is right
  0.951 of the time and finds 0.708 of the treebank's subjects after a verb (floors 0.93
  and 0.68). The parse's own subjects, which would have meant storing it and re-reading
  every Russian text, were right 0.848 of the time. A lit word that is not the subject
  teaches the wrong sentence, so the lens says less and is right.

### Governed prepositions on the card — 2026-10-13

David, 2026-10-13, closing Hebrew's fourth hard spot under "A badge is a promise, checked"
(2026-10-12, below). A learner gets governed prepositions and *et* wrong longest: חיכה
takes ל־, פחד takes מ־, דיבר takes עם, and nothing in English predicts which.

- **The verb's card says what it takes here**: "Takes ל־", or "Takes עם · על" for a
  verb with two. A letter written onto the next word gets a maqaf (ל־); a word of its
  own is shown as written (על, את).
- **The argument's card says the verb it goes with**: "Goes with חיכה ל־", on the noun
  and on the preposition's own word where it has one.
- **It says this line, not the dictionary.** The IAHLT treebank marks every case-marked
  argument `obl` and does not separate a governed preposition from an adjunct, so the
  card claims only which preposition marks which verb's argument here. The core seven
  (ל ב מ על עם אל את) are the ones shown; the long tail (בשל, לאחר) is meaning, not
  government.
- **Read off the syntax every annotation already stores** (`annotate/governed.py`), so
  texts annotated before this show it without being read again. Measured against the
  treebank's own triples, with a floor (`governed_precision` on iahltknesset).
- The research says a lens is this spot's surface, not feedback. The lens and the
  practice question are settled under the practices (#440).

### Done marks nothing; knowing them all is a choice — 2026-10-13

David, 2026-10-13, of the press at the foot that marked every word never marked: "they
shouldn't become real marks - if they want to mark that they know all words, let them!"
and "if they know all the words they know all the words - let them decide that as they
like". This amends "The press says both halves" in "The foot is one block" (2026-09-25,
below), and the line in "No word is assumed known" (2026-10-12, above) that the finish
press marks every word with the rest.

- **The press finishes and marks nothing.** It says "Done", or "Next" and "Finish" in a
  playlist, and nothing more. It is what walking past the last word puts the keyboard on,
  and what Enter then presses, so a reader who walks to the end and presses on has
  marked only what they marked.
- **Marking the rest is its own press, under it**: "Done, and mark 12 words known" (or
  Next or Finish), "Done, I know it" for one word, in the quiet link style. It is shown
  only while there are words left to mark. It finishes and marks, with the one Undo, as
  the old press did. The question and its chips above ("12 words here you haven't
  marked. Do you know them?") now introduce this choice.
- **Names and numbers are cleared only by the marking press.** The plain press marks
  nothing at all.
- **"…without marking" is gone**, in both languages: finishing without marking is now
  what the press does, so there is nothing to say it apart from.
- **Gestures are unchanged.** A swipe, an arrow or a video key still finishes without
  marking.
- The ids say what they do: `#done-go` finishes, `#done-mark` finishes and marks.

### A shared link shows the mark — 2026-10-13

David, 2026-10-13. The public pages carried no `og:image`, so a link to targum shared
anywhere showed a bare line of text, and Meta's crawler asked for `/null`. Every public
page now names one picture: the lockup on paper and "Learn Hebrew from anything." under
it, 1200 × 630, in §4's paper and ink and §5's reading face (`brand/link-preview.png`,
drawn by `scripts/link_preview.py` from the lockup's own geometry).

- **One picture, for every page that has a public head**: the front page, the Library, a
  text's page, a series, the weekly, the guides. A page's own cover is not used: one
  picture is the identity, and a text's cover is the reader's, not the link's.
- **English on every language's page.** No Russian motto exists in the strings, and a
  line is not invented for a picture.
- **Served at `/link-preview.png`**, before any account check, since a crawler has none.
  A meta tag is read by a crawler and never fetched by the page, so "readers fetch
  nothing" holds: no reader's page loads it.
- **A page with no address names no picture**, rather than a relative one a crawler drops.

### Each share says what it is a share of — 2026-10-13

David, 2026-10-13. After a finish, home's card said "You know 34%" and the line above it
said "96%", both unlabelled, so a reader saw two figures for one text that seemed to
disagree. They do not: the finish counts the part just read, and the card counts the
whole text. Both stay, and each now says which.

- **The finish names the part.** The finished box's middle tile reads "known in this part"
  under its figure, and the line a press lands on reads "+12 known · 96% of this part · 3
  looked up". A text in one part says "this text" in both places, since there the part is
  the text.
- **Home names the whole.** Continue's card, the welcome-back card and Your targums' meter
  read "You know 34% of the whole text".
- **What it amends:** the tile label "known here" in "The finished box is three figures"
  (2026-09-25). The figures, their order and what they count are unchanged, and known
  still means marked ("Known means marked, everywhere a share is shown", 2026-10-11).

### The card says a Hebrew word in letters you read — 2026-10-12

The pronunciation line on a Hebrew word card was phonikud's IPA, bare: "hithaˈleχ",
"toldˈot", "ˈkal". A beginner cannot read χ, ʁ or ˈ, and nothing on the card said what
the line was (known issues 2026-10-12, 1.6). Worse, כָּל, one of the commonest words in
the Tanakh, read "kal": phonikud says every plain qamats as "a", and a qamats qatan is
written with the same mark.

- **The line is a romanization now, cut into syllables, with the stressed vowel under an
  acute**: הִתְהַלֵּךְ is "hit-ha-lékh", תּוֹלְדֹת "tol-dót", כָּל "kol". The
  acute is how a Russian card already marks stress ("рука́"), so one convention serves
  both. A word of one syllable carries none. Alef and ayin are not written; the hyphen
  says a new syllable starts.
- **In the interface's own alphabet.** Latin for English, Cyrillic for Russian
  ("хит-ха-ле́х"), because a Russian reader reads Cyrillic first and that is how Russian
  books for learners of Hebrew write it.
- **No label.** A word in Latin letters under a Hebrew word, hyphenated and accented,
  reads as how it is said; a label would be the line's one piece of chrome and say less
  than the line does. The IPA was the thing that needed a label, and it is gone from the
  Hebrew card. The build still stores IPA, and the romanization is drawn from it on the
  page, so nothing is annotated again.
- **French keeps its IPA** ("The card says the word as it is said here"): its liaison
  consonant and its tie are written in it.
- **"inferred" is unchanged.** It follows the romanization exactly as it followed the
  IPA, for the same reasons.
- **A closed list says the qamats qatan** (`pronounce.QATAN`): כָּל and a few words whose
  qamats is qatan wherever they appear (חָכְמָה, אָזְנַיִם, תָּכְנִית, קָרְבָּן, חָפְשִׁי, מָרְדְּכַי,
  אָמְנָם and their kin). A meteg on that qamats marks it as gadol, and a word carrying
  one is left alone, except כָּל, which has no reading with "a" for a meteg to choose. It is applied when a page is drawn as well as when a word is read,
  so a text on the shelf says "kol" at its next render, without being annotated again. A
  listed word is read off the list, not guessed, so it does not say "inferred"; a
  qamats qatan guessed by rule would still need its own amendment to "What we inferred
  says so" first.

### Torah and Judaism opens scripture, past reach — 2026-10-12

Found in the signed-in QA walk, 2026-10-12: a reader who answered "Torah and Judaism" and
"I'm just starting" opened a 2008 basketball article. Every Tanakh and Judaica row on the
shelf is rated vav, so "a subject whose rows are all more than a rung past it gives way"
("The arrival is a page of its own, and a text they can follow", 2026-09-28) dropped them
all, and the modern shelf answered a subject that only scripture can.

- **Where no subject is in reach, Torah and Judaism is answered by scripture**: the
  easiest Biblical row filed under it (by the catalogue's difficulty, a voiced one first),
  however far past the rung. On the shelf today that is Genesis 1:1–6:8.
- **A subject they can follow still comes first**, as before, and every other subject
  still gives way to the modern shelf at their rung.

### No word is assumed known — 2026-10-12

David, 2026-10-12: the "assumed known" feature is removed. It is the reversal of "An
advanced reader is not asked about the commonest words" (2026-10-07, below), which drew
the commonest bands plain on a Hebrew page for a reader who named a rung from bet up.

- **Every word on a page is asked about until the reader marks it**, whatever rung they
  named. It is drawn by its own mark or as new, it is in the queue the arrows walk and in
  "N left", and the finish press marks it with the rest. *(Since 2026-10-13 only the
  marking press under it does: "Done marks nothing; knowing them all is a choice".)*
- **The card no longer says "assumed known"**, and the string is gone in both languages.
- **The rung itself stays.** The arrival still asks it, and "Your Hebrew" on the You page
  still changes it, because it still seeds the first text, the Library's band and how hard
  the conversation writes ("The arrival is two questions"). The You page's note now says
  that rather than the commonest words.
- **Known still means marked** ("Known means marked, everywhere a share is shown",
  2026-10-11), and now nothing else is drawn as known either.

### A film that errors after a picture is loaded again — 2026-10-12

David, 2026-10-12: a video "cuts off after the first few lines randomly and we go into
full screen text", in every way of standing. The only thing that puts the picture away by
itself is the film's error, and it read every error as a sidecar that never travelled: it
swapped to the inlined audio and took the picture's switch away for the rest of the visit.
The cause of the error itself was not caught on a machine of ours, so David chose a guard
and a record. A film that has already shown a picture is loaded again at the second it was
on, playing if it was. Three errors in a minute, or a film that never gave a picture, is
still the audio reader. Each error goes to the record as a control named for the browser's
error code, so the next one says what it was.

### Russian has a switch in the bar — 2026-10-12

David, 2026-10-12: "I also want a more logical and obvious way for Russian L1 speakers to
switch to Russian." Once signed in, the only way was Your account's "Read and translate
into", two pages from anywhere a reader is. Asked, David chose the top bar, "very
minimal", and only for a likely Russian reader.

- **EN · RU beside the language menu**, on every desk page that draws the menu. Two Latin
  codes and a dot, the front door's and the arrival's own, so nothing in the bar is
  Cyrillic. No pill and no border: the one in use is ink, the other soft ink.
- **Drawn only for a signed-in reader who may read Russian**: the account already reads
  Russian, or the browser lists Russian or a language of the countries where Russian is
  shared, as the arrival reads it ("Russian is shown to somebody who may read it",
  2026-09-28). Everybody else sees nothing new.
- **A press is the account row's choice, said the same way**: the account reads that
  language, its readers are written again with it (no spend), and the page is drawn again
  in it.

What it does not change: the language menu is still the language being learned, and Your
account still offers every language the interface speaks.

### The first finish goes home — 2026-10-12

David, 2026-10-12: "the user isn't explained what to do after completing their first
targum — they should be logically redirected to their 'your targums' page." The arrival
opens a text directly ("The arrival is three plain questions", 2026-10-09), and its first
Done drew the ink block and the next part in place. That told a new reader what to read
next and nothing about where their reading lives. Asked, David chose each of these:

- **The first Done in a language leaves for Your targums**, in that language, the way a
  playlist's Next leaves for its next item ("The foot is one block", 2026-09-25). The
  press is the same press and says the same thing: it finishes the section and marks
  the words it says it marks. The text they read is at the head of Continue when they
  land.
- **What the press did is said there, once, in the arrived line**: "Finished <title> ·
  +12 known · 96% · 3 looked up · Undo", and nothing else. No explainer: home's Continue,
  the suggestion and the upload say what the page is. The line stays for the visit, since
  it is how a new reader learns where they are, and a reload does not say it again. Undo
  takes back the finish and the words, as it does on a playlist's next item.
- **Once per language, in this browser.** The first Russian finish goes home for a reader
  who has finished a dozen Hebrew texts. A language with a finish already on record,
  including any from before this change, is never sent anywhere.
- **Only the press.** Clearing the last word still finishes in place. Never in a playlist,
  where the press already leaves; never off a disk, in a preview, or signed out, where "/"
  is not their home.

What it amends: "the increment is still drawn only where the section is finished in
place" holds, and for this one finish the place is home's line, not the ink block. The
"You already know N words in this one" moment (2026-09-19, "Three moments in ten
minutes") is not said on a finish that leaves, and waits for the next finish in place.
What it does not overturn: nothing on the way spends, the press is the reader's, and it
says what it does before it is pressed.

### The first save keeps the Saved page too — 2026-10-11

David, 2026-10-11, QA decision D4 (READER-03). With no connection, a page that was not
saved opens Saved on this device with "That isn't on this device". The worker can only
open that page from the cache, and it was kept only when the reader had once opened it
online. A reader who never had, which is most, met the browser's own error page instead.

- **The first text saved, by a press or by being opened, keeps the Saved page beside
  it.** Saving is the consent to keep what makes a saved text findable again. It is asked
  once, after the text is in, and only when the page is not kept already.
- **It is never one of the texts.** It is indexed as a page: it is not listed, not counted
  against the recent texts the reader chose, never let go to make room and never pushes a
  text out. Eviction works on texts exactly as it did.
- **It never costs the save.** A Saved page that cannot be had is not written down, and
  the text stays saved.

### A page asked for signed out is a door back to it — 2026-10-11

David, 2026-10-11, QA decision D2. Signed out, every page but the front door answered
with the holding page, "Coming soon", on the reasoning that a sign-in form shown to
somebody with no account is a wall that looks like a mistake. The people who actually
meet it are not strangers: they are readers whose session ran out, or who bookmarked
`/you`, `/add` or a reader, most often on a phone. They were told the product does not
exist yet, about a page they had been reading, and nothing brought them back to it.

- **A page route sends a signed-out visitor to the door, carrying the page.** A 303 to
  `/account/signin?next=<path and query>`, wherever the door would have been needed
  (hosted, or once an account exists on a machine somebody runs). Data routes still
  answer 401 with JSON, a thumbnail still gets the holding page, and `/` is unchanged:
  the front door while it is open, the holding page while it is shut.
- **The page rides in the mailed link, not a cookie.** The door's form posts it with the
  address, the link reads `…/account/enter?t=…&next=…`, the page the link opens posts it
  with the press, and the press lands there instead of home. A link opened in another
  browser, or a day later, still knows where it was going. Continue with Google carries it the same
  way, by the sign-in's `state`. A Connect waiting on the sign-in still goes first.
- **A new account lands on the page too, not on `/welcome`.** Somebody who followed a
  link to a text came for the text; home asks the arrival's questions on their next visit
  there.
- **Only a page of ours.** `next` is checked at every step (`serve.safe_next`): one
  leading slash and not two, no backslash, no scheme or host, nothing below a space, at
  most 1,024 characters, and not the door itself. Anything else is dropped and the press
  lands home, so the door is never a redirect somebody else can choose.

### On a phone, the drawer closes when you leave the page — 2026-10-11

David, 2026-10-11, QA decision D7. "A drawer left open comes back undimmed" (2026-10-09,
below) kept the drawer open across pages and said that on a phone it comes back as the
sheet, because there is no room beside the page. In use that sheet covered the page the
reader had just chosen: "Open your targums", pressed inside the drawer, opened Your
targums under a full-height sheet, and the page they asked for was behind it.

- **On a phone, leaving a page closes the drawer.** The next page does not bring it back,
  and forgets it was left open (`targum:talk` is cleared on load). "A phone" is where the
  CSS draws the drawer as a sheet: 48rem and under on the chrome's pages, 60rem and under
  on a reader, so the two can never disagree.
- **The conversation is kept.** It is the box's, not the page's: the pill opens it again
  where it was.
- **At a desk nothing changes.** A drawer left open comes back beside the next page,
  undimmed and under its bar.

### An ignored word can be taken back, and found under Ignored — 2026-10-11

David, 2026-10-11, QA decision D6 (DESK-11). On Your Words, ignore sits a word's width
from known on every row, and pressing it took the word off the list at once: To work on
and All both left it out, no Undo followed, and no view showed it again. A press meant
for known lost the word without a sign. Now:

- **The row stays, with Undo.** For eight seconds the row says "דרך is in Ignored" with
  Undo after it in teal, the shape a deleted text's row has on home. The keyboard goes to
  Undo, and the row waits while Undo has focus. Undo writes back the stage the word had,
  through the same store and the same sync the press used. On a phone the row sits in
  the list, so it scrolls clear of the bar of places like every other row.
- **Ignored is a tab after All**, drawn once a word is ignored. It lists the ignored
  words, each with its five stages, and pressing a stage there puts the word back on the
  list.
- **All is everything on the list**, which is the number the head gives. It used to show
  ignored words too, while the head did not count them.

The practice card is unchanged: a word ignored there leaves the card, and is found under
Ignored.

### Known means marked, everywhere a share is shown — 2026-10-11

*Since 2026-10-12 there are no assumed words at all ("No word is assumed known", above);
the paragraphs on what the assumption still did describe a page that no longer exists.*

David, 2026-10-11, QA decision D5 (READER-06). The reader counted the words it assumes
from the rung named on arrival ("An advanced reader is not asked about the commonest
words", 2026-10-07) as known, and the contents page and the Library count only the words
a reader has marked. So one text said 25% known in the reader and 0% on its contents
page. The QA pass recommended counting the assumed words everywhere; David chose the
other way, because the figure is what the reader has said, and the word list it is
measured against is kept as only what the reader said.

- **Every figure for how much of a text you know counts marks only.** *(Since 2026-11-04
  a text's figure is our estimate, always labelled so, where the marks do not settle it:
  "A text's figure is our estimate until your marks settle it". The marked figure itself
  still counts marks only.)* The bar's "N of M
  known", the list's "N% known here" and the finish box's "N% known here" (which takes
  the bar's figure) count a word as known only when it is marked known. With a rung named
  and nothing marked, the bar reads "0 of M known".
- **What the assumption still does.** An assumed word is still drawn plain, still left
  out of the queue the arrows walk and out of "N left" and "N words to mark", still left
  out of what the finish press marks, and its card still reads "assumed known". So "M"
  can be more than the known words plus the ones left: the difference is the words the
  page took from the rung and is not asking about.
- **What it no longer does.** It no longer adds to any known count or share.
- **An ignored word is out of the total everywhere** (2026-10-13, known-issues 1.18). The
  reader always left the words a reader ignored out of "M", since ignore says "this is
  not vocabulary"; the shelf, the Library, a playlist and the contents page counted them,
  so one text read two figures. `coverage.measure` now leaves them out as the bar does.

### The focus ring is teal everywhere — 2026-10-11

David, 2026-10-11, QA decision D3. The public pages moved their ring to teal on
2026-10-02 and left the product's gold, on the reasoning that the reader stands on paper
and the gold is the product's own. Measured, the gold does not hold up on paper either:
2.71:1 on the reader's `#fbf9f5`, 2.48:1 on raised paper `#f3efe7`, 2.80:1 on a card
`#fffdf9` and 2.31:1 on the desk's ground `#ece7de` — every one under the 3:1 WCAG 1.4.11
asks of a focus indicator. So a keyboard reader inside the product could not reliably see
where they were, and the app had two focus colours.

- **`--focus` is `#1f6f6b`.** Teal measures 5.63:1 on the reader's paper, 5.17:1 on
  raised paper, 5.83:1 on a card and 4.81:1 on the ground. It is the colour a focused
  field already rings in (§13), so a field and a button now say "here" the same way.
  One token, in `tokens.css` and in the two public sheets that carry their own copy of
  the tokens; the 2026-10-02 override on the front door goes, since the token says it.
- **On ink, teal on ink.** Teal is 3.05:1 on the film's frame `#171614`, which passes by a
  hair, and §4 already gives teal on ink as `#6fb8b3` (7.91:1). The frame sets `--focus`
  to `--focus-on-ink`, so the picture's own presses (play or pause, the size grip) ring
  in that. No other focusable control stands on an ink surface today; one that does
  takes the same line.
- **The gold stays where it is not focus.** The mail's mark keeps `#b8935e`, and so does
  /connect's underline under the chosen app, which had borrowed `--focus` for it and now
  names the value.

`test_brand.py` holds `--focus` to teal and `--focus-on-ink` to `#6fb8b3`, and fails any
stylesheet whose ring or `--focus` is the gold.

### The row under the picture goes to the next part — 2026-10-11

David, 2026-10-11, in Theatre on the middle of an uploaded video: *"there is no button in
theater mode to go to the next part in the video"*. "Next part" came up under the picture
only once the voice reached the last line or the film ended ("One press gets the whole
video, a part at a time", 2026-10-07), and Theatre's other way on was the pager at the
foot of the transcript. So in the middle of a part there was no way to the next one
without opening the transcript and scrolling to its end.

- **The row under the picture says which part, with the parts either side.** Last in the
  row, after Transcript, behind its hairline like the rest: "Part 2 of 6" in the row's
  quiet type, a thin ‹ before it ("Previous part") and a thin › after it ("Next part"),
  both links, labelled, and reached with Tab. Part 1 has no ‹ and the last part no ›, as
  the pager has none. It is drawn only where there is more than one part.
- **Next part from the row is the door's press, not a second one.** Ready, it opens the
  part. Still being made, it does what the door does when pressed: the door comes up
  under the picture to say "We'll open it when it's ready", and opens the part when it
  is. Failed or refused, the door is where it says why and offers Try again. It asks the
  box for nothing the page has not already asked for, so no new spend and no new path to
  `Library.press` and `claim`: the one ask is still the page's own on the reader's visit.
  Nothing plays by itself and nothing advances by itself.
- **Beside has it too, because the row is one row.** Beside's line under the row stops
  saying "Part 2 of 6", since the row now does. Where the row runs short — Theatre at a
  narrow desk with the transcript open, or Beside — "Loop this line" says "Loop", as it
  does on a phone, so the track keeps its length.
- **Not on a phone, and not in a playlist.** A phone's row has already given up its
  length and Transcript to fit, and the transcript with its pager is right under the
  picture there. In a playlist the row's own Back and Next stand instead, as before.

What stays: the door at the end of a part and the end card under the picture, the pager
at the foot of the transcript, and the one-ahead making of parts.

### Theatre is the picture with its text under it — 2026-10-11

David, 2026-10-11, looking at an uploaded video in Theatre on a desk window: *"theater -
the text is to the right side, the video isn't central. Text is supposed to be
underneath."* The picture stood at the left with empty paper under it, the transcript was
a column at the right, and the word list stood beyond that. This overturns the bullet
"Theatre opens with the transcript in a column at the right" in "The word card, the end
of a part and Theatre are the boards'" (2026-10-09), and the clause of B · Theatre that
opened the transcript as a panel at the right with the picture growing smaller for it.

- **Theatre opens with the picture large and in the middle**, and the line being said set
  large under it, as B · Theatre first drew it: its words tappable, with their levels,
  and the English under it. It always opens this way. Nothing is kept about the
  transcript, and the old `targum:film-panel` is read by nothing.
- **The transcript opens under the picture, never beside it.** The picture stays in the
  middle at the top, and the transcript runs below it at the reading measure, centred
  under it, with "Transcript" and its × at its head. So Theatre is always one column and
  Beside is the side-by-side view, and that is the one plain difference between them.
  While the transcript is open the line being said is lit there and not set again under
  the picture (audit Q10, 2026-10-09).
- **The picture stays put while the transcript scrolls**, under the bar, as it does on a
  phone. A picture that scrolled away would leave a reader reading a film they could no
  longer see, and the voice follows its line in the transcript anyway, keeping it in
  view under the picture. To leave the text its room, the picture's full size with the
  transcript open is held to about half the window's height; the grip still takes it
  down from there and never past it.
- **What stays:** the grip and the size it keeps, the end of a part under the picture
  (the transcript steps aside for it, as before), Next part, the keys, the step back
  while playing, and the phone, which was already this. The word list stays the panel at
  the right, as on every text, and the picture and its text centre in what is left. A
  playlist at a desk keeps its rail at the right in the same way, with the text under the
  picture; its end still opens the transcript, now under the picture.
- **In a short window the picture keeps half the room, and what is under it keeps a
  measure of its own** (David, 2026-10-11, a screenshot at 1138 by 526: "design messed
  up in a few ways"). The picture's width is worked out from the window's height, and
  with a flat reserve under it a short window made it a small box in the middle of a
  wide page; with the row, the line being said and the doors tied to that width, the row
  ran out to the right under a playlist's rail and the line wrapped a phrase to a line.
  The picture now keeps at least half the room under the bar, and the row, the line and
  the doors stand centred on it at the picture's width where it is wide and at 44rem —
  the row's whole length with a playlist's Next in it — where it is not. The same
  screenshot showed the count of known words run under the play button: the rule that
  hides the count and the English title between 961 and 1200 pixels (2026-09-14) had
  been overruled by later ones, and holds again.

### Listening is a view of its own — 2026-10-10

David, 2026-10-10: build listening mode now (audit 2, "Only David can decide", 3). Boards
ListenPhone, ListenWordPhone and ListenLock; ListenDesk is superseded and was read for
intent only. A text with a recording can be listened to with the page put away: the
picture, the line being said, and the player under them, on a phone and at a desk.

- **One player.** The view is drawn over the reader and drives the reader's own
  recording (`TargumPlayer`). Nothing in it plays, seeks or keeps a place on its own, so
  the strip, the bar's play and the view always agree, and the place a reader stopped at
  is the one Continue already reads.
- **Opened by a press, never by itself.** The strip's ⌃ and ⋯ → Listening → Listening
  view open it; ▾ and Escape put it away. It stays open from one part,
  or one playlist item, to the next for as long as the tab is open
  (`targum:listen-view`, in session storage); a reader who opens a text afresh gets the
  text.
- **What it shows is the board's.** The text's picture (from this box's `/thumb/` where
  the page is served, its letter on the colour of its kind where it is not, so a reader
  off a disk still fetches nothing), its title, "Ruth · Part 2 of 4" and "Saved" where
  this device keeps it. Then the line before, faint; the line being said, large, with
  the word being said in the teal wash; its translation; the line after, faint.
- **The steps are lines.** Back and forward move a line, where the strip's step is a
  word or five seconds: someone listening on the move is following sentences. Back from
  the middle of a line is the top of that line, as a player's back is. "Loop this line"
  is a switch, and it holds the line the voice is on until it is pressed again.
- **A word tapped pauses the voice** and opens the reader's own card over the view (board
  ListenWordPhone): the picture shrinks, the line says "paused", and the card gains
  "Keep listening", which closes it and plays on from the second it stopped, as its × does
  ("Close and keep listening"). The word said from the card does not move that second.
- **Up next is what will play, in the order it will play.** Outside a playlist, the
  parts of this text after this one; inside one, the playlist's next items. "Play in
  order" is the same switch as the playlist's Play on (`targum:play-on`), so one choice
  covers both. A row is a press that opens that part or item listening.
- **The lock screen follows the line** (board ListenLock). Outside a playlist the Media
  Session says the title and the part, carries the line being said, and its back and
  forward step a line; its scrubber seeks. Inside a playlist the lock screen stays the
  playlist's, as "Listening plays on by itself" (2026-10-09) set it.
- **A part ends with the screen locked and plays the next**, when Play in order is on:
  the page hands its player to the next part's recording, as a playlist does between
  items, and the view says what is playing now, with "Open it" to go there. With the
  screen on and the view open, the next part opens in it. With the screen on and the
  view put away, a part ends as it always did, at its foot.

Where it departs from the boards, deliberately:

- **No drag and no ×** on Up next's rows. The queue is the text's own order or the
  playlist's, and a playlist is changed in one place, its page. A second place that
  reorders it, from a sheet over a moving recording, is a second way to lose a set.
- **No minutes over Up next.** The board's "42 min queued" needs every item's length, and
  a part's length is known only once its page is open; the head says how many are queued.
- **No Up next mixing the two.** Inside a playlist the board lists the rest of this
  text before the playlist's items, but a playlist moves to its next item at the end of
  a part. The sheet says what will happen, not what the board drew.
- **Saved for offline**, the board's third phone, is the saved page that "Your account is
  the board's sections, and Saved on this device its two columns" (2026-10-09) already
  draws; this entry adds nothing to it.

What it does not change: nothing plays on arrival from a link, the bell or the playlist
page; a word card still asks and marks what it did; a part finished by listening is
finished without marking, as a swipe finishes it; motion stays optional, and nothing in
the view animates under reduced motion.

### A pressed card follows its build — 2026-10-10

David pressed Read on a news quote in the AI Assistant. The card said "We're getting it
ready. You'll find it in Your targums." and nothing else for a long time, and the
finished text showed only after he refreshed the page: "it wasn't clear for a long time
that it was loading, and it required me to refresh the page to see it."

- **Pressed, the card is its build's progress.** The button and More options give way to
  the stage in words (`bring.build.*`, or "Waiting behind {n} builds" in the queue), the
  desk's building `.meter` (done over total, a sliver before anything is counted), and
  the server's own line, `said`, which is the sentence `check_job` gives a host. The
  card in the conversation and the card in someone else's chat say the same thing.
- **It asks `/job/<id>` every two seconds, and only while the build is under way**:
  queued, being read or being made. It stops at done, failed or refused, when the card
  leaves the page, and after five asks in a row that reach nobody.
- **Done, it is the title and Open it**, a link to the reader, with "It's ready to read."
  It does not take the reader there. Only Send with a file and a line that says no more
  than "open this" opens the reader by itself (2026-09-07), and that still rides the
  card's own follow rather than a second one.
- **Failed or refused, it says so on the card**, the build's own sentence with the clay
  mark, or the refusal panel where the rail sent a way on (2026-10-09).
- **A card drawn mid-build follows it too**: a conversation come back to while its text
  is being made picks the build up.
- **The card's facts are in the desk's face**, with tabular figures, as §13 keeps counts.
  They were in `ui-monospace` (§5's detail face for counts), which in a conversation read
  as a terminal ("73 sentences"). The monospace stays for keys and hexes.

### Signing out empties both copies, and an empty list waits for the account — 2026-10-10

David signed out of a test account and into his own on one browser, and his own account
looked deleted until it came back a few minutes later. The server had lost nothing. A
reader keeps a second copy of everything in IndexedDB (`durable.js`), and sign-out, which
happens on a page that is not a reader, emptied only `localStorage`. The next reader he
opened put the test account's emptied list back over his.

Three rules now hold. Signing out empties `localStorage`, the IndexedDB copy and the
saved texts, and waits for them before the page moves on (`sync.js`, `clearLocal`). A
reader never restores a copy written for an account other than the one signed in here,
or for anybody once this browser has signed out (`durable.js`). And every `/sync` says
whose record it carries: the server refuses a push for anybody but the signed-in
account, and a page left open from before a change of account reloads instead of
pushing.

Your Words and Progress no longer say "nothing yet" the moment they find an empty
browser. They wait for the account's first answer, because on a browser that has just
signed in, the words are on their way.

### Upload records again, and its box takes what you want — 2026-10-10

David, 2026-10-10, overruling two of the defaults "Upload is the board's" (2026-10-09,
below) took for him. The board still governs the card; these two are drawn into it.

- **Record is back**, beside Choose a file: the desk's outlined `.btn` with the microphone
  glyph, in teal's wash while it records, with the word turning to Stop. It is `speak.js`,
  the composer's recorder, and it is drawn only where the browser can record. The clip is
  taken as a held file, "Recorded just now · 0:42", and goes up the chunked door and onto
  the priced card like a dropped recording: the press records and spends nothing, and only
  Confirm does. On a phone it stays when Choose a file gives way to the dashed place.
- **The box says "or say what you want" again**, after the board's examples and the
  language chosen. A description is looked for in place on Upload, as a turn of the
  conversation on the rails every turn is on, which it already was. **Ask targum stays
  gone**: Upload is the one press, and the talk drawer is still where a reader asks for
  something to read.

### Dialogue, Chat History, and no Practise with nothing to practise — 2026-10-10

Three calls of David's, 2026-10-10:

- **The Progress ladder says "Dialogue"** («Диалог») *(Conversations since 2026-10-28, where the
  kind is named, and the ladder is the texts' own levels: "Your level leads with what you
  can read", above)*, where its first rung said "A
  conversation" («Разговор») while the Library called the same kind of text "Dialogue".
  One kind has one name, so the headline follows: "You'd follow a dialogue", "A dialogue
  is the place to start" («Вы поймёте диалог», «Начните с диалога»). This amends the
  wording in "Your Progress is a story in three parts" (2026-10-09).
- **The drawer's list of past conversations is "Chat History"** («История чатов»), where
  it said "Chats" beside "New". "New" stays. The page's title is unchanged.
- **Home's Practise line is left out when there is nothing to practise.** The line under
  the welcome back ("18 of your words are due a look · Practise") opens Your Words'
  practice card; where that card has no word in a line the reader read, `/account/due`
  says nought and the line is not drawn, rather than sending the reader to an empty
  card. The practice card on Your Words was already hidden when empty. This amends
  "Home says welcome back after a week away" (2026-10-09).

### The Talk pill keeps its own room at a desk — 2026-10-09

Audit 2, gap 3. The pill floats at the window's bottom-right corner, and since "The boards
are the desk" the column runs to that corner too. It covered the Library's second
"See all →", the Words table and the Upload card on home. Only a phone kept room for it
(#684).

- **At a desk the pill says "AI Assistant"**, as the phone's pill does too ("ИИ-ассистент"
  in Russian), and so does its accessible name, so what is read out is what is seen
  (David, 2026-10-10: "change this button to 'AI Assistant'"; it said "Talk", as the
  boards drew it). The drawer it opens is still "Talk to targum". At 1440 it now fits in the margin outside
  the 1248px column, and nothing on the page moves.
- **Narrower than that, the page gives up the pill's reach at its end edge only.**
  `talk.js` measures the reach as `--talk-room`, and the body's end padding is that
  reach less the column's own padding. The bar keeps the whole width. A control clear of
  the pill across the window is clear of it at every scroll position.
  `test_at_a_desk_the_talk_pill_covers_nothing` holds this at 1024, 1280 and 1440.
- *(Since 2026-10-23, targum-internal#523 and targum#919: the start edge keeps the same
  room as the end once the window spares it, so the column stays centred and narrows in
  the middle instead of sliding: 1198px at 1440 in English, less in Russian, whose pill
  says more. So a page asks its own width whether two things fit side by side, never
  the window's (2026-10-24, after Your Words ran its table under Practise these at 1440);
  `test_desk_fit_browser.py` holds each page it fixed from 360 to 1920.)*

### A drawer left open comes back undimmed — 2026-10-09

Audit 2, gap 4. "Talk is a sheet over a dimmed page" (below, the same day) put the scrim
under the drawer, and the drawer stays open across pages (§13), so after one conversation
every later page opened dimmed under a 460px sheet until it was closed: a modal that
followed the reader around.

- **Only a press dims.** The scrim stands under the drawer when the reader presses Talk
  on this page, or a door that opens it (Ask targum on Add, a conversation from the
  palette). Escape, ×, the grab and a tap on the scrim close it, as before.
- **A drawer brought back is a panel beside the page.** When a page opens the drawer
  because it was left open on the one before, it comes back without the scrim and
  without moving in. It stands under the page's bar, so the bar stays usable.
- **At a desk it still stays open across pages.** Somebody mid-conversation who follows
  a link has not finished talking.

**A default, David to overrule.** The other answer is to close the drawer on navigation
and keep only the conversation. David took it for phones on 2026-10-11 (above, "On a
phone, the drawer closes when you leave the page"); at a desk this entry still stands.

### Home says welcome back after a week away — 2026-10-09

P16 of the polish plan. Boards WelcomeBackDesk and WelcomeBackPhone: home, for a reader
who comes back after a gap.

- **The trigger is seven days.** Home is in its welcome-back form when the newest place
  the reader has in any text (`Store.places`, merged with this browser's own
  `targum:places`, so it works signed out too) is seven or more days old. Any language
  counts for the gap, so reading Russian yesterday means no welcome on the Hebrew home.
  Reading anything ends it, because reading moves the place. Nothing is stored for it and
  nothing is counted: it is read off places that already exist.
- **What it shows is the board.** A line, "Welcome back. You stopped at part 2 of … on 24
  September." (chapter where the text has chapters, nothing where it has one part), the
  newest place in the menu's language as one large card, and under it "18 of your words
  are due a look · Practise". The large card has the picture on the left (on top on a
  phone), what it is and which part, the title in its own face, where it stopped and how
  much of it is known, the bar, and "Pick up where you stopped" in teal. Continue follows
  without that text. What came out while they were away is in Continue already, marked
  New, as on any day.
- **"Due a look" is not a schedule.** targum has no spaced repetition, and the practice
  card says nothing is due ("Your Words is one table and a practice card"). The count is
  the words still being learned (steps 1 to 3) in that language that have not been marked
  since the reader left (`/account/due`). Practise opens Your Words, where the practice
  card is. The line is left out when the count is nought, the practice card has nothing
  to show (2026-10-10, above), or the reader is signed out.
- **No streak guilt.** The page never says how long they were away, never says a run was
  broken, and has nothing to clear. The gap decides the form of the page and is never
  shown, which keeps "The streak is the longest one, and the current one is refused"
  whole.

What it does not overturn: nothing on home spends, a brand-new reader still sees the
arrival or the one line, and Continue, the shelf, the suggestion and the upload are where
they were.

### Every mail is the board's, and the last one says the account is gone — 2026-10-09

P18 of the polish plan. Boards MailsDesk, MailsPhone, MailsRu, SubMailDesk and
SubMailPhone, with David's calls of 2026-10-09. "Mail is drawn, and fetches nothing"
(2026-09-27) still holds whole; this is what changed inside it.

- **The app's palette, the mark's too.** The mark's columns are ink `#1c1a17` and gold
  `#b8935e`, the app's own, where they were the paper values (`#201e1b`, `#a5824f`). A
  heading is the reading serif at 500, 26px (20px on a phone), as the boards draw every
  mail's; it was the sans at 700. The card's corner is 14px.
- **A picture is a tile drawn in CSS.** "Your text is ready" and each thing in the daily
  mail carry their text's first letter, paper on ink, in a cell with a background colour,
  and a play badge on a video's. Nothing is loaded, so a client that blocks images loses
  nothing. A Hebrew title is in the Hebrew face at 500, right to left.
- **"Your text is ready" is a tile, the title and Open**, with one quiet line under the
  title (uploaded by you, what it is, its parts, its length) and "It's at the top of Your
  targums now, under Continue". Open is the one press whatever the medium, as the board
  draws it: the label over the title already says Ready to watch, listen or read, which is
  what the verb on the button was for (copy audit, 2026-09-28). **No vocabulary strip**:
  the mail says the text is there, and its words are met in it.
- **The digest's masthead is מבט השבוע** with the week's date in Hebrew, as the reader's
  own title is. The subject keeps the public name, Weekly News Digest.
- **The daily mail keeps what it says** ("Everything new comes in one mail a day") and is
  drawn as SubMail draws one thing: each item a row with its tile, its title in its own
  face and a line under it. The foot is one line, why and then Unsubscribe from all of
  these · Your subscriptions. The one-click header and the List-Id are unchanged.
- **The account-deleted mail.** Sent once, when the grace period is over and the rows are
  gone (`Library.purge_departed`), to the address that is about to mean nothing to targum.
  It says when they asked, when it went (`GRACE_DAYS`, seven days later), what went, that
  nothing of it remains, and the day the last nightly backup that held it rolls off
  (`backup.KEEP`, fourteen nights). It says we kept no copy and cannot restore one, and
  that it is the last mail to the address. Transactional, so no list headers. It is in the
  language the page was in when they pressed Delete (`person.said`, schema 44), English
  where that is not known. **There is no export mail**: an export is a download, and it is
  instant. The purge runs every night at 03:00 UTC inside the server, as well as at
  start-up, so the mail goes the night the seven days end, not on the next restart.
- **Drawn on the boards, not built:** the series' own mail (The weekly portion: Noach) and
  SubMail's mail a video and its capped twin. Everything new comes in the one daily mail,
  and an item waiting on its cap is a row in it.
- **A render harness.** `targum mails --out DIR` writes every mail in every language the
  catalogue has, as HTML and as text, from sample data (`mail_samples.py`), and sends
  nothing. It is how a mail is put next to its board.

What it does not overturn: nothing fetched, light only, a plain-text half beside every
HTML one, and every list mail's one-click unsubscribe and List-Id.

### Free and Plan, behind a switch — 2026-10-09

P15 of the polish plan (David, 2026-10-08 and 2026-10-09; boards PlanPricing,
PlanPricingPhone, PlanUpgradeMoment, PlanTopUp and PlanAccount). **Everything here sits
behind `TARGUM_PLANS`, which is off.** *(2026-11-15: it goes on with open signup; see
"Signup opens before payments, and the beta is comped to Plan".)* With it off nothing
changes for anybody: every
account keeps 480 credits a month and a word list of any length, and Your account keeps
its one early-access plan. What the switch turns on:

- **Two plans: Free and Plan.** The paid one is called just "Plan". Free gets **60
  credits a month** (an hour); Plan gets **480** (eight hours), at $16 a month or $39 every
  three months. Reading, the library, word cards and text uploads are unmetered on both.
  Until there is a payment provider nobody is on Plan, so on means the operator alone
  (`Person.admin`), which is how a box can be tried with plans on before anybody can buy
  one (`plans.paid`). *(Amended 2026-11-15: the accounts of switch day, and those let in
  from the waitlist while invitations go out, are on Plan until 2027-03-04, and the
  provider is Paddle; see the two entries of that day.)*
- **The free word list holds 300 words.** A word counts while it is being learned (stages
  1 to 3, across every language). A word marked known or ignored does not, so reading
  goes on marking as it always did. A reader already past 300 when the switch goes on keeps
  every word; only a new one is refused. It is refused at the card, where the press is,
  as a panel in place, and again by the server when the word arrives by sync, so a second
  device cannot go round it.
- **Monthly credits start fresh on the 1st, and topped-up credits stay until they are
  used.** The first is what the ledger already did (`SUM(length)` since the 1st). The
  second waits for a provider: nothing can buy a credit yet, so nothing stores one.
  *(2026-11-15: the provider is Paddle, and a top-up is stored once its checkout is
  live.)*
- **No top-up on Free.** A free reader out of credits is offered the plan; a reader on
  Plan is offered Top up. Both are greyed.
- **Chatting stays included on Free**, held by the daily rail and not by the month's 60.
  A turn's seconds still go into the one ledger, as they always have ("A cost is
  credits"), so a great deal of talking uses some of the month; a message is about five
  seconds, and 60 credits is some seven hundred of them. A voice made for a text is not a
  turn and comes out of the 60 like any other audio.
- **When a plan ends, its channel and podcast subscriptions pause.** The next round of the
  poller finds the owner may no longer subscribe to something that builds by itself and
  pauses the subscription, rather than leaving its items to wait. Resume is refused on
  Free with the same panel; the series and the news stay on, because they are free.
  Nothing cancels a plan yet, because nothing starts one; the operator's switch going on
  for a free reader is the case that exists, and it is the same case.

What it does not overturn: a build is still quoted and pressed, `Library.claim` is still
the one gate and the job rows the one ledger, and a cost is still credits.


### The plans page is the one place money shows — 2026-10-09

"A cost is credits" (2026-09-23) says there is no money anywhere inside the product. It
keeps holding everywhere but one page: **`/plans`**, which says what Free and Plan are and
what Plan costs, in US dollars, because a price nobody may read is not a price.

- **Signed in only, and only while plans are on.** It is linked from three places and no
  others: the Plan card on Your account, the panels a free reader meets when they reach
  for the plan, and the foot inside the app. The front door stays a waitlist, with no
  figures (2026-09-16), and a stranger asking for `/plans` is sent to sign in.
- **Every pay button is drawn and greyed**, with "Payments open soon" beside it: Start the
  plan, Start a plan, Top up, Switch and Cancel plan. There is no payment provider and none
  is chosen. *(Amended 2026-11-15: Paddle is chosen, as merchant of record, with a hosted
  checkout by redirect; the buttons stay greyed until it is live. See "Payments are
  Paddle's, by a hosted checkout".)* *(Amended 2026-11-18, David: Start the plan and Start
  a plan are both **Upgrade**, Switch is gone with the quarterly cadence, and a reader
  comped to Plan sees no pay button at all, only "Payments open soon".)*
- **A cost is still credits everywhere else.** The panels send the reader here for the
  price; no panel, card or mail carries a figure in money. *(Amended 2026-11-18, David:
  the panels no longer name the plan's credits either. They say what happened in one
  short line, "Your free word list is full." or "You've used this month's free credits.",
  and /plans says the rest. The old two-sentence panels read as AI and said too much.)*
- **What the board drew and is not here:** the tax line (no checkout exists to add it;
  2026-11-15, the tax is Paddle's as merchant of record, on its checkout),
  the example of hearing a chapter read aloud (its figure was a placeholder), "Hear any
  text read aloud" among Plan's lines (a free reader hears text too, inside their 60),
  and receipts and a payment method on Your account (there are none). The library's size
  is said without a count, because a count baked into a page is out of date by the next
  catalogue change.


### A free reader meets the plan where they reach for it — 2026-10-09

The fifth surface's panel in place ("A refusal is drawn on one of five surfaces") gets one
more way on: **the plan.** Where a free reader reaches for something Plan has, the panel
says what they reached for and what a plan gives, with Start a plan greyed, "Payments open
soon", and See plans, and its quiet line says what still works. It is drawn in four
places *(amended 2026-11-18, David: the panel says only what they reached for, in one short
line; what a plan gives is on /plans. The quiet line stays only where it carries a fact
the reader needs next, the day credits reset; the word list's is gone. The press is
**Upgrade**)*:

- **Subscribing to a YouTube channel or a podcast**, on the confirm page: Subscribe stays
  greyed, and the panel says the cap it would have had and how many credits are left for
  opening its videos one at a time.
- **Out of credits on a video's next part**, under the picture, and on any other press
  the month's credits refuse: the refusal's `act` is `plan` rather than `top-up`.
- **A recording uploaded that needs more credits than are left**, on Upload's card:
  "It needs 45 credits and you have 12 left this month", then the plan.
- **The word list at 300**, on the word's card.

A reader on Plan who runs out is offered Top up instead (PlanTopUp): 60, 180 or 300
credits, greyed, with Prices beside it. Nothing changes with the switch off: the refusal
is the `top-up` one it was, and there is no word cap to meet.

### The connector's pages are the boards' — 2026-10-09

P14 of the polish plan, after "The boards are the desk" and "The desk's controls are one
layer" (the same day). Boards ConnConnect, ConnConnectPhone, ConnApprove, ConnConfirm,
ConnConfirmPhone and ConnCards, with David's calls of 2026-10-08.

**/connect** is the board's page, for everyone: *(Amended 2026-11-14: signed in, it
also says which apps are connected, linking to Account; see "A signed-in reader's
/connect says what is connected".)*

- **The hero** says "Learn Hebrew in" and the chosen app's name in teal, underlined in
  the mark's gold, over the line it always said. Under it, the address in a field with
  Copy, and three facts: free to connect, set up in two minutes, chatting is included.
  Beside it, a conversation in a host's own plain chrome with targum's text card in it,
  drawn as ConnCards draws it, so the first thing on the page is what a reader gets. The
  name in the heading is the app chosen in the tabs below; it no longer turns over by
  itself.
- **"Connect in two minutes."** The apps as pills, each with its letter, the chosen one
  in the teal wash; its steps in one card, numbered in round counters; and beside them
  the approval page in small ("You see what it can do before you connect"), in the same
  catalogue keys as the real one, so this page cannot promise what that page does not ask.
- **"Every chat starts from what you know."** Six cards in a three by two grid, each a
  line glyph in the teal wash, a title and one sentence: something to read next, the fix
  and why, words where you met them, playlists, subscriptions, and nothing starts without
  you.
- **"Before you connect."** The questions as hairline rows with a chevron, the title in
  the serif beside them at a desk.

What goes: the dark "How it works" block (the board has none; the dark block David kept
on 2026-10-08 is the host cards' dark reading, not this), the playing demo and the
animated set-up screens, the "Works with" row (the tabs are the same list), "What it
sees" as a section of its own (it is the small approval page beside the steps now), and
the specimens inside the feature tiles. A signed-in reader gets the app's bar, as on
every desk page; a stranger gets the public bar, "You'll need a targum account", "New to
targum?" and the waitlist close, because the page is still the one a stranger is sent
to, and an account still comes off the waitlist.

**The approval page** keeps the sign-in family's lockup and one card (it is the middle of
something started elsewhere) and takes the board's furniture: "Signed in as" the
address, with its letter, and **Not you?**, which signs out and comes back to the same
request, so somebody at a shared computer grants nothing on another's account. Each scope
has its line glyph in the teal wash, between hairlines. The `chat` scope's line is the
catalogue's, with "And offer texts, playlists and subscriptions, which you confirm here,
on targum" under it, and then a well: "Chatting is included." over what a confirmed text
uses and the credits left this month, with the time they come to. Where the reader is
held to no allowance the well leaves the count out. This amends "The grant is one
press, and chatting is included" (2026-09-24) on one point, the board's: the page used to
name no allowance at all, and now names the month's balance with the time of audio it
comes to beside it, never a cost of chatting, so a reader knows what a confirm will draw
on before granting the scope that lets one be offered. Connect, in the primary with its
arrow, and Not now, quiet, sit on one line. The grant is still one press ("The grant is
one press, and chatting is included", 2026-09-24), and nothing on it is ticked.

**Signing in on the way** says "Sign in to finish connecting {app}." as its heading, and a
connection lost on the way through the mail (connect-lost) is drawn on the door as the
board draws it: the clay mark, "We couldn't finish connecting", the reason in one
sentence ("You started in another browser, or too long ago"), and Sign in. A request we
could not check keeps its page, with the same clay mark over it.

**The press pages keep the full top bar** (David, 2026-10-08). The press for one text
(`/build/`) and for a set (`/set/`) stand in the app's shell as the subscription's confirm
page already does: the bar, a 640px card in the column, "From an assistant" as a chip at
its head. One text says its length and how much is known over its title, the English
under it, how long until it is ready and in how many parts, then a hairline, the credits
it uses with what is left this month, and **Confirm** — it said "Read this" — with Not now
beside it, which goes to Your targums and presses nothing. A set says "A playlist" over
its name with how many texts, each text a row with its tick, its letter tile, its title
and what it uses, then the total with what is left, and Confirm. The press is still the
form post it was, and `Library.press` and `claim_set` are still the only roads to the
rails: the bar adds ways off the page, never a way to press.

**The host cards** take the board where the host lets them, and keep the dark reading:
each card opens on a head row, the mark, **targum** and what it is (Something to read,
For you to confirm, Getting it ready, Ready to read); a text card is one card with a row
for each text, its picture, its title, its facts with a small leaf meter of how much is
known, Listen as a round button and the door as a teal word with its arrow; the offer card
ends on a foot that says nothing starts until you confirm, beside "Confirm on targum".
The one card for a set and a subscription is "A third card, the offer". **A word's
stages, where a host card ever draws them, are read-only**, with "Open on targum" as the
way to change them (David, 2026-10-08): a card never presses, and a stage is a write.
There is no word card yet, so nothing draws them today.

What still differs, deliberately: the board's frame from the video over the press for
one text is not drawn, because a text not yet made has no picture of ours to show, and
fetching the platform's would be a page of ours loading somebody else's image.

### A card's picture comes from targum.page — 2026-10-09

"A card in someone else's chat" (2026-10-06) said a card fetches nothing but a
recording. The boards draw each text in a card with its picture, and a row of titles
without them reads as a list of strings. So a text card may now load **an image from our
own origin, and only a picture of ours**:

- **Covers only.** A library text's cover, drawn for targum, served by `/cover/<id>`: a
  door of its own, with no cookie and no key, because a host's frame never carries
  either. It answers only for an id the catalogue has, so a reader's upload, its picture
  or anything in somebody's home is never behind it; everything else is the same 404 as
  an address that is not there.
- **News keeps its drawn tile.** An article a publisher put out is drawn as a letter on
  the news colour, as on the desk: its picture is the publisher's, and a card never
  shows it. So is a text of the reader's own, whose picture is theirs.
- **A letter first.** Where there is no cover, or it does not load, the row is the
  letter on the colour of its kind, never a broken square.
- **Declared, not assumed.** The card's frame names targum.page in `resourceDomains`
  (the extension's field that reaches `img-src` as well as `media-src`), and nothing
  else. The address goes in the result's `_meta`, beside the door, never in what the
  model reads.

It still fetches no script, style or font, and nothing from anybody else. The connect
page's example card is drawn from the same door.

### Talk is a sheet over a dimmed page — 2026-10-09

P19 of the polish plan, after "The boards are the desk" and "The desk's controls are one
layer" (the same day). Boards ChatDesk and ChatPhone. The pill stays the only door, in
ink (#684); this is what it opens.

- **The page dims under it, at every width.** The drawer floated over an undimmed page at
  a desk, and the reader read on beside a conversation about it. Now the shared `.scrim`
  lies under it everywhere, and a tap on it closes the drawer, as Escape and × do.
- **At a desk it is 460px from the window's end edge, top to foot**, on the floating
  shadow, where it was a 26rem card inset under the bar. **On a phone it is a sheet up
  from the foot** to just under the top of the window, with the shared `.sheet-grab`,
  which closes it.
- **The head**: "Talk to targum" in the reading serif at a section title's size, the ×
  as a line glyph, and, in a reader, **"About:" and this part of this text** as a chip in
  the teal wash, so it says once what the conversation is about. A desk page names
  nothing there: there is nothing in front of the reader to be about.
- **The suggestions and the Reading line stand only while the conversation is empty.**
  Once there is a turn the thread has the room, and the chip says what it is about.
  In a reader the box says "Ask about it or write in {language}", or "Ask about it"
  where that does not fit (David, 2026-10-28, targum-internal#472; "The box's line is
  measured, not cut", 2026-11-09).
- **The conversation's own look**: the reader's lines in the teal wash at the end edge,
  sized to what was said, targum's on the page; a door to a text ("Open …") is the
  primary, a pill at its words' width, where it was an ink block — "A door's one press is
  the primary" (the same day). The box in the drawer is one field, as the board draws it:
  the well's border round the `+`, the line, Speak and Send.

What it does not change: what the conversation may say or spend, the one pill, and the
reader fetching nothing until the pill is pressed.

### Your account is the board's sections, and Saved on this device its two columns — 2026-10-09

P12 of the polish plan, after "The boards are the desk" and "The desk's controls are one
layer" (the same day). Boards AccountDesk, AccountPhone, PlanAccount (the plan card
only), ConnYou, OffSavedDesk and OffSavedPhone.

**Your account** is one column at the board's 880px, with its title over it, and a card
for each section:

- **Credits.** The balance is in the reading serif ("480 left this month"), with the rate
  and the day the credits come back under it, a meter of what is left, and "One credit is
  a minute of audio or video. Reading uses none." The rate stays beside the balance ("A
  cost is credits").
- **Plan.** There is one plan while targum is in early access: "480 credits a month while
  targum is in early access · back on November 1". Top up's two buttons (60 and 180
  credits) are drawn and greyed, with "Payments open soon" under them, as the refusal
  surfaces draw Top up until a payment provider is chosen *(2026-11-15: Paddle, greyed
  until its checkout is live)*. There are no receipts to list,
  no plan to change and no money anywhere.
- **Your languages, as rows.** Each language being learned has Remove, except Hebrew,
  which the server also keeps on. "Start another language" offers the rest. "Read and
  translate into" sets the language for meanings, translations, menus and buttons, and
  the page reloads when the menus' language changes. The board draws "Interface
  language" as a row of its own. Here it is one control, because on the account it is
  one setting (`strings.reading_language`, from what you read into). A second control
  that moved whenever the first one did would say there were two settings when there is
  one. An account that reads into both English and Russian keeps that as an option of its
  own. "Your Hebrew" (the rung, 2026-10-07) is the last row, because it changes which
  words a page draws as known.
- **What's connected**, as ConnYou draws it. Each app has a row with its letter, its name,
  "Connected 22 September, again 6 October, last used …", and "It may:" followed by one
  line for each scope, in the approval page's own sentences. The chat line ends
  "Chatting is included." Two grants with the same name are one app connected twice
  (Claude registers itself again each time it reconnects), so they share a row, and
  Disconnect takes both. *(Amended 2026-11-14: "It may:" lists the union of the scopes
  on the app's live tokens, leaving out an expired access token, so a scope that still
  works is never hidden. Connecting again revokes the older grant.)* "Connect another
  app" leads to /connect.
- **Your prompts** and **Telegram** are unchanged in what they do, and drawn on the
  desk's components.
- **Account**: the address *(amended 2026-11-14: "Ways to sign in", one row for the email
  link and one for Google with Link or Unlink; see "Sign in with Google goes live, and
  signup opens to anyone")*; Saved on this device, with Open; Export your data, with
  Download (the instant download, `/account/export`); "What we record as you go" with
  its two controls, where the box keeps such a record; Correcting a meaning, with its one
  press and the grant; Sign out; and Delete your account, set apart, in clay, with the
  seven days said beside it. A press that cannot be undone is now drawn as the boards
  draw it, with clay around it as well as in it (`.btn.ghost.outline.danger`,
  shared.css).

What goes, each because the board draws none of it (David's #13, left open; the defaults
taken, for him to overrule):

- **The name field.** The account keeps what was said before, and the conversation
  still reads it. It is not asked anywhere now.
- **"Your reading"** (the tally and its three links). The tally is Your Progress's,
  Saved on this device is a row of Account, and subscriptions are a tab of Your targums.
- **The explainers.** "Hebrew always stays on…", the long paragraph on what is recorded
  and the essay on correcting a meaning are each now a line under their own row.

What is not drawn because nothing behind it exists: the email address's Change, receipts,
and "Brought in this month" on a connection.

The Hebrew form of address went with the name and came back the same day, as a `.seg`
row of Your languages shown while Hebrew is learned, because the conversation still
reads it and a setting that changes behaviour stays reachable.

**Saved on this device** takes its two columns at a desk: at the left, "Saved on their
own" and "Saved by you" as tables with column heads (picture, title over what was kept,
kind, size, a tag for how it came to be saved, Keep and ×), and at the right, Room on this
device (the figure in the serif and a meter), Saving on its own (the switch on in the
primary) and Remove all, outlined in clay. On a phone it is one column with the room
first, and each row is its picture, its title, its kind and size, a pin and ×. A text
saved on its own can now be let go with × as well as kept. Nothing saved yet is said
inside the card the rows would be in. The pictures go through the one tile path,
`TargumCovers.picture`, which amends "What is saved is a page of the account's" (above):
the letter on the colour of its kind is drawn first, and the text's own picture
replaces it only once it has loaded. With no connection the tile stays a letter and is
never a broken square, and the page still asks the server for nothing it needs.

### Upload is the board's: a field, a place to drop, and the card beside it — 2026-10-09

P11 of the polish plan, after "The boards are the desk" and "The desk's controls are one
layer" (the same day). Boards UploadDesk and UploadPhone. "Add is one box, for any medium"
(2026-09-13, below) still holds — one card takes a link, a pasted text or any file, and
nothing is asked before it is read — but the box is drawn as the board draws it:

- **A field, "Paste a link"**, with the board's examples as its placeholder and, after
  them, "or some Hebrew" in whichever language is chosen: a pasted text is still taken
  here, and a field that said only "link" would hide that.
- **A dashed place to drop**, "Drop a file, a photo of a page, or a post here", with
  Choose a file. It is the desk's one dashed line, because it is the one place that is a
  target and not a thing. On a phone it says "Choose a file or take a photo of a page" and
  is itself the press. The whole card still takes a drop.
- **"The text is in [Hebrew ▾]" beside Upload**, the board's filled press. The language
  left Change for the card; it is named alone, and how far along it is goes under the
  box. Change keeps the language read into, a translation of your own and a transcript of
  your own.
- **What works**, the board's list, under the card: articles, videos, podcasts, PDFs,
  photos of pages, e-books. It replaces the line of what can be read and the line about
  credits.
- **The priced card stands at the right** at a desk and under the box on a phone, where
  it is scrolled into view when it is drawn: what it is in a quiet line, the title in the
  reading face in its own direction, how long until it opens, a hairline, what it uses
  with what is left this month at the far end, "That's about 5 hours 54 minutes of audio.
  Nothing is used until you confirm.", and **Confirm** across most of the row with
  **Cancel** beside it. Confirm was Open; the press spends, and Confirm is the standard
  verb for one that does. Cancel puts the card away and leaves the box as it was. What
  was found at a link stays on the card, under the title.
- **Every surface is the desk's component**: the cards are `.card` (the notice, the box,
  the summary, Change's choices, a post brought by hand, what is already in the library,
  and the priced card), the presses `.btn`, and a refusal is still drawn where #667 put
  it — under the field (the field's well, outlined in clay), a panel in place of the
  price, the connection's banner.

What goes, each because the board draws none of it (David's #12, left open; the
defaults taken, for him to overrule):

- **Record.** A voice note is still brought as a file, and the phone's chooser offers its
  own recorder; the conversation's Speak is unchanged. *Back since 2026-10-10 (above).*
- **"Say what you want" and Ask targum.** *The placeholder offers it again since
  2026-10-10 (above); Ask targum stays gone.* The placeholder no longer offers it, and the
  button that handed a description to the talk drawer is gone; the drawer is where a
  reader asks for something to read. A description typed into the box anyway is still
  looked for in place on Upload, as a turn of the conversation, so it is never met with a
  refusal.
- **"It may already be in the Library."** The library still answers while the box is
  typed in (targum-internal#251), before anything is priced.
- **The balance line above the box.** The balance is said on the priced card, with its
  rate ("A cost is credits"); where it is spent, the panel with Top up greyed still stands
  on the page.

What stays that the board does not draw: **Bring a post**, a text button beside Choose a
file, because a post typed in by hand (targum-internal#158) is not a thing that can be
dropped.

### A playlist is drawn as its boards, to the end — 2026-10-09

P9 of the polish plan, after "The boards are the desk" and "The desk's controls are one
layer" (the same day), on boards PlaylistsTab, PlaylistDetail, PlaylistSwipeDesk and
PlaylistSwipePhone, PlaylistEnd and PlaylistMake, and their phones. The rulings it keeps
as they stand: the swipe is the press while reading, listening plays on by itself, one
press takes a set and it is made on the end card, and a byline says "By you", "From an
assistant" or "From targum" — now in search too, which said "made by you". Where it
goes past them:

- **A playlist's page is a table with heads** — Title · Length · Known · Offline — and
  the Offline column ticks each text this device keeps (`offline.js`'s index; nothing is
  asked of the server). The known share in a row is the number alone, the head saying
  what it is. Move up and Move down come into view on the row the pointer or the focus
  is on; the drag by the grip is the move for the eye, as the board draws only the ×.
- **The playlist's name is the page's title.** "Your targums" over "‹ Playlists" goes on
  a playlist's own page; the tab keeps it.
- **"Save for offline" says its size before it is pressed**, as a pill beside Continue:
  each text's own plan (`/offline.json`, which spends nothing), added up when the page
  is drawn and only while nothing is kept.
- **The row you are on says where you stopped**: "You're here · Part 4 of 4 · stopped at
  0:31", from the account's own place for that text (`Store.places`), the part only
  where the text has more than one, the time only where a recording was playing.
- **A playlist wears its cover everywhere it is a row**: the tab, search, the add menu
  and the next set on the end card. The add menu and the end card are drawn inside a
  reader, which carries no `covers.js`, so they draw the same four squares from
  `/thumb/` themselves.
- **The end is a screen of its own**, over the reader and beside the rail, with its own
  head ("‹ Mornings · The end") in place of the reader's bar; the rail's End is marked
  where the reader now is. **"All 41 new words" opens out in place**: the server sends
  the rest of the new words (up to 200) with their meanings from the texts' own
  glossaries, so nothing more is fetched and no model is asked. The next set's rows say
  what each text is, how long, how much is known as a meter, and its credits.
- **What comes next is a card at the foot of the text**, on a phone and a desk alike —
  its picture, "Next · 3 of 6", its title and what it is — and a press like Next that
  marks nothing, as a swipe. **The board draws it as a sheet fixed over the foot of a
  phone; it is drawn in the flow instead**, at the end of the text where the swipe that
  leaves the text is made: a fixed sheet would cover the lines the band at the foot
  keeps clear (the reader's `room()`), and a second thing in that band is the collision
  the band exists to prevent. Under a large picture at a desk, Next is the board's pill:
  "Next [picture] באוטובוס ↓"; on a phone that row is narrow and the pill says Next.
- **Add to playlist is the board's**: "Add רות to", a row a playlist with its cover, its
  count, "you're in it" on the one the reader is in, and "✓ In it" where the text
  already is — still a press, because a playlist may hold a text twice. At a desk New
  playlist opens a small window on the dim (Name, what it starts with, Cancel, Confirm);
  on a phone the menu is a sheet from the foot on `.scrim` with its `.sheet-grab`, the
  name field in it, and the reader's own ⋯ sheet steps out of the way while it stands.
  The playlists page's own sheet is the same window, its refusal under its field.

Left for the reader's package (P7), because it moves the Theatre layout in `reader.css`:
the board's transcript in a right column beside the picture. The rail's ticks on texts
finished are not drawn, because the playlist does not yet know which of its texts were
finished rather than passed.

### A series is one page of the desk, for everyone — 2026-10-09

David, 2026-10-09, on the audit's question 10 ("strangers keep the marketing landing while
signed-in readers get the in-app page?"): **no — one in-app page for everyone.** A reader
who was signed in and opened `/weekly`, `/parasha` or a cycle met the public landing: the
front door's bar with Sign in in it, a hero selling the page to them, the waitlist's form,
the whole reader in a frame, Why targum and Made honestly. Boards SeriesWeekly,
SeriesPortion and SeriesCycle (and their phones) draw a page of the desk instead, and that
is now the page at those addresses, signed in or not.

- **The app's bar and the board's page.** "← Library"; the series' tile, its name in the
  serif at 34px with its Hebrew, one line of what it is and one of how often it comes
  ("Every Shabbat · seven aliyot and the haftarah · free"); Subscribe at the top right
  with the line that says where new ones go. Then the current one as a card, what comes
  next beside it, and the past under it.
- **Subscribe is one press, because a series is free**, and it is a switch with two
  states that look different: Subscribe filled in the primary with a bell, Subscribed
  tonal with the bell ticked. No confirm page for a series met on its own page; the
  confirm page stays for what is not free and for a press made from somewhere else ("A
  monthly cap is the second press that lasts").
- **A stranger gets the same page, with a sign-in prompt** where Subscribe stands, and
  every reading opens for them as before. No waitlist on these pages and no pitch.
- **Read marks are Read and Started, never "missed"** (David, 2026-10-08). They are the
  account's — a section finished (`Store.finished_sections`) and the place a reader
  stopped (`Store.places`) — drawn by the server when the page is asked for. Nothing is
  marked for a stranger, and a past one not opened is not marked at all.
- **The weekly** is this week's issue at three levels as three cards, each with how much
  of it the reader knows, and "Read at Simplified" for the one chosen. **The level is
  chosen for the reader**: the hardest one whose words they would follow (the Library's
  "Read it now", 90% known), else the one they read last, else Simplified. `/weekly` sends
  each reader to it, and the address of each level is still its own page.
- **The weekly portion** is this Shabbat's: its aliyot as rows, each Read, Started or
  where the reader stopped, the haftarah under them, "Pick up at aliyah 3" as its press,
  Diaspora and Israel as a choice of two, next Shabbat beside it and the past weeks under
  it. The PDF is a quiet press at the top, with the reader's own defaults.
- **A cycle** is today's reading, and **the month as the contents of the book**: a cell
  a day of the Hebrew month, each with what it reads, a tick on a day read, today ringed.
  Never as a streak: no count of days in a row, and no gap drawn as a miss. Tomorrow and
  the other cycles stand beside it, and the cycles this shelf cannot carry say why.

What this retires, each marked where it stands: "The weekly, the parasha and the dailies
are drawn as the front door is" (2026-09-27) — the front door's bar, hero, waitlist and
closing section are off these pages; "The weekly landing carries the press" (2026-08-31)
— the outlets' marks and the stack of front pages went with the hero; "A landing page has
a headline the reader never needs" (2026-08-31) — these pages have none now, and the step
stays for the front door; §6's "the weekly's front" among the pages whose copy sells; the
frame of the whole reader on the page, and the te'amim switch beside it — a row opens the
reader, which has its own; and the boxes beside Download PDF ("The week's sheet is a
download", 2026-10-04), whose choices the reader's ⋯ still makes. The focus ring is the
desk's here, as on every desk page.

What it keeps: every address, its title, its description, its canonical and its
`hreflang` alternates, and `?lang=`, which still chooses the page's language for a
stranger — these are still the pages a search engine sees; the robots rule (`noindex`
until a corpus is indexed); the weekly's sources, every one linked, and the credits a
recording's licence asks for, folded at the foot as "Sources and credits"; the fifty-four
portions, listed there too, so every one is a link away; the weekly's anonymous
subscribers and its two mail doors; and that nothing on these pages spends.

### A subscription's page is two columns, and the tab is a table with its filters — 2026-10-09

P10 of the polish plan, boards SubDetail, SubConfirm, SubsTab and SubCapped, after "The
desk's controls are one layer" left a subscription's page to this package.

- **One subscription's page wears no tabs.** "‹ Subscriptions" in teal is the way back;
  the head is its picture, its name in the serif with its Hebrew, and its facts, with
  Pause and Unsubscribe at the right. Then two columns: what it brought, newest first,
  each with its picture, its state (New, Watched, Read, Waiting for November 1) and one
  press, then "Out while it was paused" and "Out before you subscribed", each item with a
  press of its own; and beside them the Monthly cap and the Mail. **The cap is a `.seg`
  of four** — 30, 60, 120, 240, each with about how many that is — and Save. On a phone
  the cap comes first, and Pause and Unsubscribe stand at the foot with what each does.
- **At the cap the page says so first** (board SubCapped): a card at the top with the
  month's credits used, what gets ready by itself on the 1st, and Raise the cap, which
  goes to the cap's choice; the items waiting say "Waiting for November 1" in clay.
- **The confirm page is the board's 640px card**: where the press came from as a chip
  ("Asked for in a conversation", "From the Library"), a 96px tile beside "Subscribe to"
  and the name at 30px, labelled rows between hairlines, the cap as the same `.seg`, and
  Subscribe in the primary at the width of its words.
- **The Subscriptions tab is the board's table**: a filter row of All, Series, News,
  Channels and Podcasts with how many each holds, the month's credits on subscriptions
  and what is left in all, and All languages; then a row each with its picture, its kind
  as a `.tag`, its newest, how often it comes, the month's credits as a `.meter` (clay,
  with Raise the cap, at the cap), Pause, and the way to its page. **The series a reader
  has not taken are offered on the tab only while it is empty**: Subscribe lives on the
  series' own pages and in the Library. This amends the 2026-10-08 amendment to "Your
  targums has tabs", whose tab listed every series with its switch.

What it does not overturn: Pause still stops the building and the mail, nothing that came
out while paused or before subscribing is built by itself, the cap is still set only by
the reader on targum's page, and a cost is still credits.

### One search, everywhere — 2026-10-09

David, 2026-10-08 (calmer surfaces, boards FindDesk and FindPhone): **one search
everywhere.** The bar's search, ⌘K and `/` open it, and **the Library's box is the same
search, opened already held to the Library**. There were three: the command palette
(2026-09-11), which found pages, texts and conversations by their titles in one spelling;
the Library's box, which narrowed the list under it by title; and the connector's
`find_text`. A reader who typed "tehillim" or ירושלם into either of the first two found
nothing, and the same question had two answers depending on the page it was asked on.

- **What it finds, grouped and counted**: Your targums (each marked Recent or Uploads),
  Playlists, Subscriptions, the Library and Words, with a filter for each above them and
  how many each holds. A row is the desk's row: its picture (`TargumCovers.picture`, the
  one tile path), what it is in the boards' one word, its band in the Library's words
  (Read it now, A stretch, Hard for now) and how much of it is known, over its meter. A
  band is said only where the reader has words to measure against; a Level menu narrows
  to one. A Library text already among the reader's targums is theirs, not listed twice.
- **It folds spelling and reads a transliteration.** Points, cantillation, stress marks,
  geresh and quotation marks come off, final letters meet their ordinary form, and the
  vowel letters full spelling adds are let go inside a word, so ירושלים finds ירושלם. A
  short table names what people ask for in Latin letters or by another shelf's name —
  "tehillim" is Psalms, "Chekhov" is צ׳כוב and Чехов (`search.py`). **Local and free**:
  no model, and the table is a file somebody edits.
- **It searches in the language the menu is set to**, says so under what it found
  ("Searched in Hebrew."), and offers **Search all languages**, with how many each
  language holds in its scope menu. Held to one language and finding little there, it
  shows a few of what another language has, with that language's badge.
- **Words.** A line in the language's own letters finds the dictionary form, on the
  shelf or on the reader's list; **an English line finds a word only on the reader's own
  list** — a meaning they kept — never the dictionary, because a word they have never met
  is not one they are looking for (David, 2026-10-08). "Texts with this word" is a page of
  its own inside the search: the forms it was found as, and the sentences on the reader's
  shelf and on the shared one that hold it, counted, one shown from each of a few texts,
  each opening its text at that sentence (`/sentence/`). It reads each text's own
  annotation through the same code as the connector's `sentences_with`
  (`tools.sentences_in`).
- **Nothing found offers what to do next**: Paste a link, or Upload it from a file, both
  onto the Upload page, which shows the credits before anything is made.
- **Recent searches are kept on the device**, in the browser's own storage, and nowhere
  else: no account holds what somebody looked for. With nothing typed, they stand beside
  the texts opened last.

What it retires: the command palette's pages and conversations. The nav holds the four
places and the pill holds the conversation, and the boards draw neither among the
results. And "The Library is shelved by how much you'd follow" (2026-10-09) kept the
Library's box and its fold "until search has its own slice": this is that slice, and **a
search typed over the shelves no longer opens the list unbanded** — it opens the search,
held to the Library. A search stored with a Library view from before is dropped, so it
cannot go on narrowing a shelf with nothing on the page saying so. *(2026-10-20, Library
QA, targum-internal#465: the box opens the search when it is pressed, typed in, or given
Enter or the down arrow, and no longer when Tab merely reaches it. Opening on focus kept
the keyboard inside the search, so nothing under the box could be reached by Tab.)*

What it does not overturn: nothing in it spends — a Library row opens its door
(`/open/`), never a build; a reader still fetches nothing, and the sentence it opens at
is found by the server; "the library is browsed, not looked up" (2026-09-17) still holds
for the shelves, and search is the looking up. On a phone the bar keeps its corners, and
search is the account sheet's row (§13), as find was.

### A contents page is a page of its own, not a small reader — 2026-10-09

David, 2026-10-08 (boards PartsBookA, PartsBookPhone, PartsVideoA, PartsVideoPhone and
PartsTanakh; the B variants were not chosen), and the audit's question on 2026-10-09:
the contents page "reads as a small targum". It was a reader page — `reader.css`, the
reader's bar, a 2:3 cover that cropped a video's frame, one "Start reading" and a bare
numbered list — and every multi-part text opened on it.

- **It stands on the desk.** The app's bar, a trail ("Your targums › Book", "Library ›
  Tanakh"), a hero card and a contents card, in the column every desk page stands in
  (`--column`). It carries `chrome.css` and never `reader.css`.
- **A book's chapters are printed contents.** Each row has its number, its title in the
  serif, its first line in the language being learned, its length in words and minutes,
  how much of it the reader would follow, and Read or "You're here". **A row's title is a
  real title, never a label**: where a section's heading is only "Section 4", "Part 3",
  "VI" or "פרק א", the label stands above it as a kicker and the first line is the title.
- **A long video's parts are a filmstrip.** Each part a wide frame of its own film, its
  time, a check when it was watched and a teal ring on the part the reader is at; a part
  not made yet is a plain cell that says it is getting ready. Under the strip, a column a
  part: its first words, how much of it they'd follow, and Watched or "You stopped at
  4:12".
- **A Tanakh book is its chapters by portion**: a strip of every chapter shaded by how
  much of it the reader knows, on the map's own steps, then the chapters in columns under
  each portion's name, each with its first verse and a check once read.
- **Continue goes where the reader stopped**: "Continue: chapter 5", "Continue: part 3,
  4:12", from the account's place (`Store.places`, targum-internal#430) and, signed out,
  this browser's. Unopened, it is the medium's first verb (§6). **Save for offline**
  stands beside it, the same row as in the reader's ⋯.
- **What a row says about the reader is the server's**, worked out when the page is asked
  for: the place, which parts were finished, and each part's known share from its own
  annotation against the reader's words. Nothing about a reader is baked into a file.

**The old index is retired, at the same address.** A reader's `index.html` is answered by
the server with this page wherever a text is served, so every link that ever pointed at a
contents page — `/reader/<name>/reader/index.html`, `/r/<key>`, `/open/genesis#12:1`, a
bell's line, a playlist's row — opens it with nothing to redirect, and `#12:1` still goes
on to the file that holds the verse. What a build writes for it is data: `contents.json`
beside the pages, and each part's frame, cut from the film already on the disk
(`frames/`). The file `index.html` is still written, for the one place no server answers:
a reader opened off a disk, which keeps the reader's own small list. A text built before
this change has no `contents.json` and keeps the old page until it is built again; the
rebuild every deploy runs writes it for the whole shelf, for nothing. The weekly's levels
and the parasha's corpus keep their own pages. *(Amended 2026-12-02, David: a portion's and a day's
page still keeps its own, and checks the aliyot a signed-in reader has finished — "A
portion's aliyot are ticked where they are read".)*

What it does not overturn: **a reader still fetches nothing** — this is a page of the
desk, which asks the server as every desk page does, and the reader's own pages are
untouched. Nothing on it spends: a book's waiting chapter keeps its Translate and Prepare
all, and a recording's part is still made by opening it ("One press gets the whole video,
a part at a time", 2026-10-07).

### A text is named in everyday words, and the pipeline keeps its own — 2026-10-09

David, 2026-10-09, on the board-against-build audit: the mockups win; **never put a
catalogue kind name or a pipeline state in front of a reader**; ladder steps are plain
words; and an interface string follows the boards' wording wherever it means the same
thing. The copy pass (P3 of the polish plan) applies that, and "Plain words for kinds and
ladder steps" in "The boards are the desk" below, to every surface that names a text —
the Library's shelves and See all, home's rows and Continue, playlists, subscriptions,
saved, search and the reader's Up next.

- **One kind, in the boards' word, everywhere.** A row or a tile says Dialogue, Video,
  Tanakh, News, Article, Novel, Book, Story, Play or Poetry, as the boards do; a shelf or
  a chip says the same words in the plural. "Scenes", "Talks" and "Bible narrative" were
  the catalogue's ids said aloud, and "Scene" on home was a fourth name for a dialogue.
- **No scene number.** "Scene 218" is where a dialogue sits in the file, not anything a
  reader chose by: the Library's tiles, See all's kicker, the column head under the
  Dialogues chip and the reader's "Up next · Scene 14" all drop it. The dialogues keep
  their order; only the number leaves the screen.
- **No level code on a row.** "Vav · C2" goes from Your targums' fact line. This amends
  "The shelf says what a text is at a glance" (2026-09-24), whose row carried the rung
  with CEFR beside it: the boards draw a row with its kind, its length and its known
  share, and nothing else about level. The rung is still measured and still sorts
  "easiest first"; it is no longer said.
- **No "hard words".** A row's "0% hard words" read as a claim about the reader and was
  noise on a twenty-word dialogue. A row and a tile say how much of it the reader knows,
  as the boards do; the measure that sorts and filters is called **Level**, the board's
  word for that menu.
- **"Beit Midrash" is "Jewish texts"**, which says what is behind the pill. The doors
  inside it keep their own names.
- **A contents page counts words, not sentences** ("1,830 words · 9 min"), as the boards'
  contents do, and a part not made yet says "Ready when you open it." A section with no
  heading of its own is "Part 3", not "Section 3".

`test_strings.BANNED` holds every word this takes off the screen, in both languages.

### The boards are the desk — 2026-10-09

David, 2026-10-09, ruling on the board-against-build audit (every calmer-surfaces board
next to what the build draws): **where the boards and this document disagree, the boards
win** — on every page, not only Your Progress, where the same day's entry below first said
so. Each rule this overturns is marked where it stands, so nobody follows it back. On the
seven places the two disagreed:

- **The column is 1248px** at a 1440 window, one token for every desk page (`--column`),
  against §13's `62rem`. The bar's row, the title, the page and the foot stand in it.
- **A page's title stands on the desk, under the bar**, in the reading serif at 34px
  (`1.9375rem`), weight 500 — never inside the bar. **Section titles are the serif at
  24px** (`1.5rem`), weight 500, against §13's "Section titles 1.25rem/700". Card and panel
  titles, body, meta and labels keep §13's sans.
- **The Talk pill is ink**, paper text on `#1c1a17`: the call to action's treatment (§9,
  "Calls to action are ink"), against §13's "one pill in the primary". Teal still marks
  every other control.
- **Tabs are tinted pills**: each a pill on the wash, the chosen one filled in the primary
  with paper text. The underlined tabs (Your targums 2026-09-26, the Library's) and §4's
  "selection is quiet ink" give way wherever a row of tabs or filters is drawn.
- **The language menu is always shown, with its badge** (Alpha, Beta, as "A language
  wears how far along it is" gives them), for a reader of one language as well as of six,
  against §13's "drawn only when the reader learns more than one language". **Flags in the
  menu's rows**, beside the tick (David, 2026-10-10: "bring back the flags here"): "The
  language menu carries flags" (2026-09-14) stands again, the menu's one exception to §1's
  and §10's "no flags", which hold everywhere else. **No greeting** at the row's far side
  (David, 2026-10-10: "I don't need the shalom, bonjour, ciao in the drop down").
- **The reader is on the new system**: teal actions, the chrome's face for its own chrome,
  Hebrew at about 21px, the board's word card, the end of a part as a card, and its menus
  as sheets. Against §13's "What stays the reader's" and §12's "the reader keeps system-ui
  for its bar" (2026-09-11). The page's lines keep §8, and **a reader still fetches
  nothing**: whatever face its chrome wears is carried in the page or falls back, as the
  Hebrew faces are. "The reader's menus are the board's", below, is the first part of it
  built: Aa and ⋯.
- **Except modern Hebrew, which stays Noto Sans Hebrew** ("The modern shelf reads in a
  sans", 2026-09-17), wherever a board sets it in Frank Ruhl. The Tanakh keeps its face.

And four calls on what the boards left open:

- **Plain words for kinds and ladder steps.** A tile or a row says what a text is in
  everyday words, one each — Dialogue, Video, Tanakh, News, Podcast, Book, Mishnah — and a
  ladder step says what a reader could follow, never its rung or CEFR code ("Vav · C2"),
  a kind id, "Scene 218", "hard words" or "Beit Midrash". Your Progress already said its
  rungs so ("The rungs are said in everyday words", the same day); this makes it the rule
  for every card. `test_strings.BANNED` holds the words as they leave the screen.
- **Home is Continue and Your targums, and nothing else from the Library.** The language
  boards (RuHome, ItHome, ArcHome and the rest) draw a library shelf on home ("You can
  read these now", "The Aramaic shelf"); Main does not, and Main wins. The one text to
  try next and the upload stay beside them ("Home is Your targums", 2026-10-08).
- **The bell and the foot stay** on a signed-in desk page, though no board draws either:
  the bell is where a build says it is ready, and the foot is the one way to About,
  Install MCP and the licence ("One foot", 2026-09-28).
- **A series page is one in-app page for everyone**, the weekly, the parasha and the
  daily cycles alike: the app's bar and the board's page, signed in or not, in place of
  the public landing a signed-in reader still gets. (Built: "A series is one page of the
  desk, for everyone", above.)

What it does not overturn: the palette, the radii, the reader's page and its fetch-nothing
rule, the voice, and every spend rule. A board that shows a price, a streak or a score
is still wrong on that point; the boards win on how the desk looks, not on what it may
say or spend.

### The desk's controls are one layer — 2026-10-09

P2 of the polish plan, after "The boards are the desk" (the same day) ruled that the
boards win. The desk drew each control again on each page: five copies of the button
(the Upload page's, the playlists', /you's, a subscription's, the doors'), three kinds
of tab (two underlined, one tinted), a segmented control in three looks (the reader's
strip, the desk's pill track, the saved page's ink pair), five meters, and a letter on a
beige box in four places. Now there is one of each, named once:

- **In `shared.css`, because the doors, the public pages and the reader draw them too:**
  `.btn` (filled, tonal, ghost, text; `.outline`, `.danger`, `.small`, `.wide`), `.seg`
  (a choice of a few: one bordered strip, the live part in the teal wash — the reader's
  menus' look, now everyone's), `.scrim` (one dim, `--scrim`, where there were three
  alphas) and `.sheet-grab` (a sheet's handle).
- **At the end of `chrome.css`, the desk's alone:** `.tabs`/`.tab` (tinted pills; on a
  phone one line that scrolls), `.card` (with `.panel`, its older name, in the same
  rule), `.section-title` (the serif at 24px), `.rows`/`.row` (a 44 or 64px picture, the
  title, a `.tag`, a `.meter`, a quiet fact), `.field`/`.well`, `.meter`, `.tag`, and the
  letter tile's colours.
- **One tile path.** Every text's tile on the desk is `TargumCovers.picture()`: home, the
  shelf, the Library, a playlist's mosaic, a subscription. A letter rests on the colour
  of its kind (thumbs.py's `tone`, mirrored in covers.js), never beige; a mosaic of fewer
  than four shares the square instead of leaving a quarter of the desk.

Where this goes beyond the boards ruling, deliberately:

- **A door's one press is the primary.** Sign in, Connect, Open it, Confirm and Subscribe
  are filled in teal at their words' width (sign-in's the width of its form), where §9
  and §13 kept them ink and full width. The boards draw ConnApprove's Connect and
  SubConfirm's Subscribe in teal. Ink stays the public pages' call to action (`.cta`) and
  the Talk pill's.
- **A card rests.** Every card is on the resting shadow, as the boards draw it; the
  panels were on the raised one. Raised is now a hover.
- **The boards' line press comes back as `.btn.ghost.outline`**, a hairline round a pill on
  the card (Download, Sign out, Pause), where §13 retired the bordered word-button. It is
  a pill now, the boards' own, not the square-cornered word it replaced.
- **The radii stay the desk's** — 16 for a card, 12 for a field — where the boards draw 14
  and 10. "The boards are the desk" keeps the radii, and two pixels is not a reason to
  add steps to the scale.
- **A card is never in a card**, as §9 always said; the subscriptions' rows and offers
  were cards inside the tab's card and are hairline rows now. `test_pages_browser.py`
  measures every desk page for it, and `test_brand.py` holds the rest: one sheet draws
  each component's look, no tab is underlined, no choice of a few is filled in ink, and
  no letter tile rests on beige.

What it leaves for the surfaces' own packages: home's rows card and its list (P4), the
Library's shelves and See all on `.rows` (P5), Your Words' table (P6), the reader's word
card (P7), the playlist page's columns (P9), a subscription's page (P10), Upload's
composer (P11), the account and the saved page (P12).

### Home is Continue and one card of rows — 2026-10-09

P4 of the polish plan, on David's calls for home (2026-10-09): **home is Continue and
Your targums and nothing else**; Continue is the last few texts opened or uploaded, each
picking up exactly where the reader stopped, what a subscription brought marked New; the
tabs are Recent · Playlists · Subscriptions · Uploads; Talk is a pill; the press says
Upload. Boards Main, HomePhone, SubHome, SubsTab and the language boards. Where this
goes past those calls:

- **On a phone Continue is a row to swipe**, a card and a bit of the next one across the
  glass, snapping card by card, as board HomePhone draws it. "Home is Your targums"
  (2026-10-08) showed two stacked cards and hid the rest; all of them are there now.
- **A book's place is its chapter**: "Pick up at chapter 2" where the text has chapters,
  "part 3" where it has parts, the time where it plays.
- **All your targums is one card of rows** (`.rows`): its title, the tabs at its head,
  "Find in your targums" once there are six or more, then a row a text — the 44px
  picture, the title with one quiet line under it, the kind as a `.tag`, the known share
  as a `.meter`, when at the end, and + and ⋯. The quiet line says where the reader is
  with it (New, Started, 3 of 6, Finished), its length, its English and its playlists,
  each cut short on its own, so a playlist's long name never pushes a row past the card
  (the cards it replaced did). A phone keeps the picture, the title and its line.
- **The chips and the order are gone** (All · New · Started · Finished, and the native
  Order select). The board draws neither; Recent is the order, and Uploads and
  Subscriptions are the cuts a reader asked for. Easiest-first lives in the Library.
- **The tabs stand where the board puts them**: in the card's head on Recent and
  Uploads, and under the page's title on Subscriptions and Playlists, which are the
  page's whole width with nothing of Continue's or the side's beside them (board
  SubsTab). One strip, moved between the two places.
- **New is said twice more**: Continue's note becomes "New from your subscriptions first,
  then what you opened or uploaded" while something new leads it, and the Subscriptions
  tab counts it ("2 new"), as board SubHome draws them. Not a badge to clear: it goes
  when the thing is opened.
- **Per language, from the language boards, inside "nothing else"**: the upload names the
  language ("Upload something in Russian"; Hebrew keeps "to read", and Yiddish says it
  takes a photo of a page); a language the library has nothing in says so in a card where
  the suggestion would stand (board YiHome; `/suggest` answers `library`); and Aramaic
  says Onkelos is met beside every verse of the Hebrew Torah, with the way to this week's
  portion (board ArcHome). Their library shelves stay off home, as "The boards are the
  desk" ruled.

What it does not overturn: nothing on home spends, no streaks and no counts to beat, and
a brand-new reader still sees the one line, the one to start with and the upload.

### The word card, the end of a part and Theatre are the boards' — 2026-10-09

The second half of P7, after "The reader's chrome is the desk's" (below). Boards
WordCardDesk, WordCardPhone, ReaderTheatreEnd and PlaylistSwipeDesk.

- **The word card.** At the card's white on the floating shadow, no border: the word
  large (twice the card's size), the meaning under it, then **what the word is here** in
  a wash line that says so ("Here: noun · f · accusative"), then the reading, the form,
  the verb's root and binyan and where it was met, as before, quieter. The stage control
  is a step larger and **the word said is a 40px press at its end**, where the board puts
  it. The copy keys wait for the pointer, as they do in a row. **Your own meaning is
  folded** behind "Add your meaning" until a reader writes one, since the board draws no
  field; a meaning written shows as it did. Ask stays, under a hairline, as it was.
- **On a phone the card is a sheet on a dimmed page**, the sheet's corners, its handle,
  and a × at its start. The dim is the sheet's own shadow, so a press on the page still
  reaches the page and puts the card away, as before.
- **The end of a part is a card.** "End of chapter 2 of 19" (of part, in a text cut in
  parts; no head at all on a text of one, David 2026-10-10: "I don't think we need it to
  say 'the end'"), the words its press would mark **shown as chips with
  their meanings**, four and "+N more", where #677 folded them behind "Show them"; then the
  press in teal and the plain finish beside it as a line press, one line under it on a
  phone. The same card under a large picture. The press keeps its words ("Done, and mark
  12 words known"), because a press says what it does; one word is asked about as the word
  ("Do you know this word?" over its chip, "Done, I know it"), never as "1 word here",
  David 2026-10-10; the board's "Mark them known and
  finish" is the same press with the count moved to the question.
- **Where the card does not fit beside the last line**, it has the last page to itself,
  and the walk with the arrows turns to that page before it leaves for the next chapter.
  The door's room under it (9rem, for the player) is not doubled when the credits stand
  under it with their own.
- **Theatre opens with the picture in the middle and the line under it** (2026-10-11,
  overturning the transcript in a column at the right that board PlaylistSwipeDesk drew).
  Its press opens the transcript under the picture, "Transcript" and its × at its head.
  At the end of a part the transcript steps aside for the end card.

What it does not change: what the card knows and asks, the five stages, the walk's keys,
what the press marks, and the playlist's own end.

### The reader's chrome is the desk's — 2026-10-09

P7 of the polish plan, carrying out the ruling in "The boards are the desk" (the same
day) on everything of the reader's that "The reader's menus are the board's" left
waiting. Boards ReaderBeside, ReaderPhone, ReaderTheatreEnd, WordCardDesk, WordCardPhone
and the language readers.

- **The chrome's face, everywhere on the reader.** `--ui` is `var(--chrome)` in
  `tokens.css` for every page, the reader's included: its bar, its card, its foot and its
  panels speak in Source Sans 3, which a reader carries in the page (the upright cut,
  since the menus). §5's "UI: system-ui" and §13's "the reader keeps system-ui for its
  bar" are retired. Where a page carries no face of its own the stack still falls back
  to the platform's, so nothing is fetched.
- **Teal for what is pressed.** The bar's play, a link out of the card, Up next, the
  pager's arrows, the practice step, the card's Ask and its fix, a live view or marks
  switch (the teal wash, as `.seg`) — every action on the reader is the primary, as on the
  desk. The brown stays where §4 gives it to what the reader has kept and to a highlight:
  a word's wash under the pointer and while marking, a row in the word list. The line of
  where the voice is is ink, as the boards draw it.
- **The line read at about 21px.** A source line is 1.25em of the reader's own size
  (21px at the default 17), at 1.85 in Hebrew and 1.6 in a Latin or Cyrillic text; the
  translation stays at the page's size, at 1.6, a step under ink (ink mixed 70% with the
  muted, standing for the boards' `#3d3a35`, so no new hex enters the palette). Against
  §5's "Hebrew and Latin share every screen at the same font-size": the line read is now
  a size above its English, in every language, which is how every reader board draws it.
  A+ and A- still move both. Modern Hebrew keeps Noto Sans Hebrew and scripture its
  faces, as "The boards are the desk" said.
- **No rule beside the English.** Under the line, on a phone or in the under view, the
  translation stands at the same edge with no 2px rule before it; the size and the ink
  say which is which.
- **Play in the bar, with its time.** On a voiced text, at a desk, the bar's first press
  is a teal pill with the drawing and the clock (the length before it plays, where it is
  after), then the speed. The video's reader has it too, over Beside and Theatre alike,
  and the row under the picture keeps its line, its clock, the speed and the loop, but
  not a second play. On a phone the foot bar is the player, as before.
- **The word list starts closed.** It was a column beside the text on every wide window
  until closed; the boards draw no column, and ⋯ → Word list or `s` opens it. A reader
  who opened or closed it keeps that choice.
- **No stamp of the cover over a chapter.** The small picture at the top of every chapter
  page (2026-08) is gone; the picture is the contents page's and the Library's.

What it does not change: the page tone, the reading serif, the hairlines between lines,
§7's glyphs, the per-line controls, pages as the default, and the rule that a reader
fetches nothing.

### The reader's menus are the board's — 2026-10-09

David, 2026-10-09, on the live ⋯ menu: "these menus do not look nicely organized as they
do in the mockup". It was one flat column in four control styles: three drawings for the
view, a saved size with an underlined link under it, rows, an "Add to playlist" pill, a
toggle, two step icons, "The recording" with another underlined link, and no group heads.
His ruling the same day: where the calmer-surfaces boards and this document disagree,
**the mockups win**, and **the reader joins the new system**: teal actions, Source Sans 3
for its chrome, menus as sheets. This entry applies that to **Aa and ⋯ only** (boards
ReaderMenus and OffSaving, with ReaderBeside and ReaderPhone; the design review's §3.8).
The rest of the reader's chrome waits for its own entry *(written the same day: "The
reader's chrome is the desk's", above)*.

- **Groups under quiet heads, in the board's order.** ⋯: *This text* (Save for offline,
  the word list, Add to a playlist, Talk to targum about it, the original, the picture),
  *Listening* (Hear first, Step line by line, Hear this section, Save the audio with whose
  reading it is under it, and on a phone Close the player), then a group with no head
  (Full screen, Keys). Aa: *How the text looks* (text size, line spacing, the highlight,
  pages, one case at a time, the chanting marks), then *Beside the text* (the level, the
  translation, the columns, shnayim mikra). A hairline between groups. The chanting marks
  are with how the text looks, not after the columns as 2026-10-08 listed them.
- **One row anatomy.** A drawing at the start (§7's strokes, 16px), the name, and the
  value or the control at the end, every row 44px tall at the least. The board's desk
  drawing leaves most rows without a drawing; the phone sheet keeps the column for one, so
  every row has one, which is also what keeps the names in a line.
- **Three kinds of control, no more.** A switch for on or off, now **teal** when on (it
  was leaf, which §4 keeps for progress); a **segmented control** for a choice of a few —
  the view, the renderings, the level, the way shnayim mikra is kept, the step back and
  on — with the live one in the teal wash; and **the row itself** for a press. No pill
  and no underlined link inside either menu. Line spacing is a row that steps through
  four spacings and says which it is on ("Comfortable"), where it was a lone drawing.
- **The key that does the same** stands quiet at the end of its row (s, f, ?) where there
  is a keyboard, as the board draws it. Talk has none: `t` reports how long the page took
  to draw, and the board's `t` was wrong.
- **Save for offline is a row** (`offline.js`; "A text is kept for offline by a press",
  below): an arrow, "Save for offline" and what it takes; saving, the bar under the
  name and Stop at the end; saved, a tick, "Saved on this device" and the size, with
  **Remove from this device as a row of its own** under it. The bar is teal: a save in
  hand is a control at work, not something learned.
- **The chrome's face in the reader.** A reader carries Source Sans 3, the upright cut
  only (about 38 kB in the page), and the menus speak in it. §5's "a reader keeps
  system-ui in its bar" is overturned for these menus; nothing is fetched.
- **The card on its shadow.** On a wide window each menu is a card (`--card`, 12px corners,
  the floating shadow, no border) under its press. **On a phone each is a sheet** from the
  foot with a handle to pull it down by or tap, the rows ruled one under the next, and the
  page dimmed under it; a press on the dimmed page puts it away, as a tap on the page did.
- **Every listening row on every width.** Hear first and the step were in ⋯ only while
  the picture was up, and Save the audio only on a phone; the board draws them in ⋯ at a
  desk too, and they stay one switch and one press with the strip's.
- **On a phone the title gives way before the tools.** A long headline kept 254 of 390px
  and pushed ⋯ off the screen; it shrinks first now.

What it does not change: what each row does, what is drawn only where it applies, the
order of 2026-10-08 inside each group, the bar itself, and the print, speed and reading
panels, which keep their look until they are asked for.

### The account menu is who, what is left, and three rows — 2026-10-09

David, 2026-10-09: "this menu can now be cleaned up as many things are accessible
elsewhere". No board draws the menu; the boards that ruled the day (AccountDesk,
AccountPhone, OffSavedDesk) name the page it leads to **Your account**, and the mockups
win over this file where they disagree, so the 2026-09-28 line "/you is 'Your profile'
everywhere" is retired: /you is **Your account**, in the menu, the palette, the page's
title and the refusal that sends a reader there.

- **Who you are**, one line: the name in ink and the address muted after it.
- **What is left**, one line: "354 credits left · back on November 1". The rate goes
  under it, muted ("About 5 hours 54 minutes of audio"), because "A cost is credits"
  (2026-09-23) puts the rate wherever a balance is, and the menu shows a balance.
- **Three rows**, with the reader menus' anatomy (board ReaderMenus): the panel runs edge
  to edge, a hairline between the head and the rows, each row a full-width line of ink at
  the body size. **Your account** (/you), **Saved on this device** (/you/saved, which
  belongs to the browser and so is a row signed out too) and **Sign out**, a plain row in
  ink where it was a tonal pill. *(A fourth, Tell us, since 2026-10-18: "Tell us is a row
  in the menu and a press on every fault".)*
- **Gone from the menu**: Your words and phrases (reached from Your Progress since the
  same day, and from ⌘K), Your subscriptions (a tab of Your targums since 2026-10-08, and
  ⌘K) and Your playlists (the Playlists tab of Your targums). Each was a second copy of
  the navigation in a corner.

### The arrival is three plain questions — 2026-10-09

David, 2026-10-09: the mockups win (calmer surfaces, boards FirstRunDesk, FirstRunPhone,
LangMenuDesk, LangMenuPhone and the Onboard boards for each language; the design review's
§3.10). `/welcome` asked for a name, then twenty subjects ("pick three or more"), then
eight rungs with their kitah letters, and never which language. It is **three questions,
a screen each**, and nothing else:

1. **Which language are you learning?** The six, each in its own greeting and wearing
   the badge "A language wears how far along it is" (above) promised the first-run choice
   would wear. The language the browser is already in is pressed to start with, so
   Continue is never asleep. It is kept as the menu keeps it — in this browser, and on
   the account through `/account/language` with `add`, which writes the whole learning
   set down the first time anything is added, so an account with no rows (Hebrew by
   default) keeps its Hebrew. Never the profile's wholesale form.
2. **What do you like to read about?** Eight subjects from the same vocabulary, as many
   or as few as a reader likes. Continue is live with none pressed: "nothing in
   particular" is an answer. **This retires "Three at least"** (2026-09-17, in "The
   arrival is two questions" below); three was a quota, and a quota on a list of eight
   is most of it. `accounts.Store.INTERESTS` still holds all twenty, so an answer given
   before reads as it did.
3. **How much <language> can you read?** The same four plain sentences in every
   language — "I'm just starting", "I can read simple things", "I read the news with
   help", "I read almost anything" (David, 2026-10-09, over the Onboard boards' per-
   language wording) — and "I'm not sure, show me a page". **No letter and no code** —
   the kitah letter beside each rung is gone, which amends "The arrival is two
   questions" in that one respect. In Hebrew the four stand for four of the ladder's
   rungs (aleph, bet, gimel, hey), kept on the account as `declared` exactly as before:
   still a seed, still outvoted by the first measurement, still never shown back. "Not
   sure" keeps none and takes an earlier one back. Your account still offers all eight
   in its own words, for a reader who wants the finer step. **Every other language's
   answer is kept nowhere**: nothing reads a level for Russian, French, Italian, Aramaic
   or Yiddish yet, so the answer places the first text along that shelf by difficulty
   and is gone. When one of them has a Library band to seed, it gets a column then.

Then the text the answers chose opens, in the language chosen; where that shelf has
nothing to open (Yiddish), home opens in that language (`/?learning=`), which is
upload-first and offers one to start with.

What goes with the old flow, each because the boards draw none of it:

- **The welcome card and "What should we call you?"** ("The arrival opens with a welcome",
  2026-09-28). The name is still the account's, asked on Your account. With the welcome
  goes the arrival's line on what targum is; the front door says it, and everybody who
  reaches `/welcome` came through it.
- **The connector's last card** ("The connector is met on the way in", 2026-09-28). The
  other three places it is met stand: a line at every finish, the banner, and the front
  door.
- **Skip.** No screen has one. Continue is live on the first two, and "I'm not sure" is
  the third's way past. *(Back on the words check's two screens alone since 2026-11-01:
  "The arrival asks which words you know".)* The interface question's "Other · Другой" was already its answer
  for somebody who reads neither.
- **The bars.** Where they are is said in words alone, "1 of 3", in the head.
- **The site's head, pill and foot**, on this page only (the review's P1): a bare head
  with the lockup and the step at a desk, a chevron and the step on a phone, and
  Continue fixed at the foot of a phone's screen.

What stands: the interface question for a browser that may read Russian, first, and
counted ("1 of 4", the OnboardRuUi boards), with EN · RU for everybody else; "Russian is
shown to somebody who may read it" in every word the page says — **except Russian's own
greeting on its card**, Здравствуйте, which is a language to learn and not a sentence to
read, as שָׁלוֹם is to somebody who reads no Hebrew. And nothing on the way in spends.

### A refusal is drawn on one of five surfaces — 2026-10-09

David, 2026-10-08 (calmer surfaces, boards ErrorSystem, ErrorCatalogDesk,
ErrorCatalogPhone and NotFound). The copy came first, in "Refusals say what to do next"
below; this is where it goes. Every refusal is one of five things, drawn once in
`reader.css` (`.fault-*`) and by `fault.js`, and a page uses those rather than its own:

- **Under a field**, for what was typed, pasted or dropped and can't be used: the field
  outlined in clay, focus left in it, one line under it. Typing again takes the outline
  away.
- **A line in a card**, for one small thing failing inside a word card, a row, a menu or a
  turn of the conversation: one ink line, a clay icon before it, and a teal text button
  after it, usually Try again.
- **A panel in place**, where the thing the reader came for can't happen now (a part, the
  voice, a build, the conversation, credits): the sentence, one teal button, and an
  optional quiet line of what still works.
- **A connection banner**, only for targum being out of reach: one band under the top bar,
  a crossed-out cloud, "We can't reach targum. This page stays open." and Try again. It
  sits in the flow under the bar, so it never covers text, and it has no ×: it goes when
  targum answers again.
- **A whole page**, for an address with nothing at it, a link that has expired and an
  account being closed: the top bar, a heading in the reading serif, one sentence, one
  button.

What this departs from, and why:

- **Clay is only ever an icon or an outline.** §4 lets clay be text at its working cut,
  and refusals used it that way: a clay sentence under the box, in the account panel, in
  the playlist menu. On the board the sentence is ink and the clay is the mark beside it,
  because a refusal is something to read, and a sentence in clay is read as a warning
  before it is read as words. §4's own note still holds: the words carry it, never the
  colour.
- **Try again is teal inside the reader too.** §13 leaves the brown to the reader, and the
  word card and the player are the reader's. But a teal thing is always a control (§13),
  and a refusal's way on is the same control wherever it stands, so it does not change
  colour at the reader's edge.
- **A whole page's one button is filled teal**, not the ink of §9's calls to action. Go to
  the library and Email us are a way back, not a door in; the sign-in page's own Send a
  link stays ink.
- **The 404 has the desk's top bar.** It stood in the holding page's frame, the mark alone
  on the ground with Sign in in a corner (2026-09-14). An address with nothing at it is
  most often met from inside, by somebody following an old link, and the top bar is how
  the board keeps them somewhere. A stranger sees the same bar, with Sign in where the
  account would be.
- **Top up is drawn and greyed.** The out-of-credits panels carry a Top up button that
  cannot be pressed, with "Payments open soon" beside it, until a payment provider is
  chosen *(2026-11-15: Paddle, so until its checkout is live)*. The sentence already
  names Top up (the entry below), and a name with nothing
  drawn behind it read as a promise; a greyed button with the reason beside it reads as a
  date.
- **The action leaves the sentence once it has a control.** "Until a surface is built, the
  sentence keeps its action" (below) is now spent where the surface exists: "Try again" in
  a sentence beside a Try again button is said twice, and "the library still opens" moves
  into the panel's quiet line.

- **A rail's refusal carries its panel apart from its sentence.** The out-of-credits,
  out-of-day and no-key refusals are a sentence and, beside it, the quiet line of what still
  works and the one way on (Top up greyed, the library, Your targums), sent as `fact` and
  `act` (`serve.Refusal`). Where nothing draws a panel, a chat tool or the Telegram bot,
  the sentence is said with its fact after it.

- **A page that could not load is the same panel** (errors QA, 2026-10-20,
  targum-internal#468). Home, the Library, Your Words and Progress each drew a card of
  their own, a serif lede and a tonal Try again, with "Try again in a moment" in the
  sentence as well. They are `.fault-panel` now: the sentence, Try again, the quiet line of
  what is still here, and Tell us. Offline, the panel says "You're offline." and leaves the
  one press to the banner. "We can't reach targum." is the one wording for out of reach.
- **A machine's word is never the sentence.** A route that answers "not found" or "bad
  request" is said through the kit as "We couldn't do that just now.", with its press.
- **A reason never stands on a button.** Where a refusal took the button's label (a
  book's Translate and Prepare all), the reason is a line after the press, and the press
  says Try again.
- **Focus follows the press.** When a refusal takes the place of the button that asked,
  focus moves to the refusal's press. It never moves on a page's first draw, and never away
  from a field the reader is in.

What it does not overturn: offline. "You're offline" and the saved-for-offline lines are
their own slice and are not drawn here; the banner says only that targum is out of reach.


### With no connection, a page says what still works — 2026-10-09

David, 2026-10-08 (boards OffOfflineDesk, OffOfflineHomePhone, OffOfflineReaderPhone,
OffOfflineUnsavedPhone, OffOfflineLookupPhone and OffBackPhone). When the browser says the
connection has gone, every page with the bar and every served reader says so, and what it
can still do.

- **The connection banner is the error surface's** ("We can't reach targum. This page
  stays open.", `TargumFault.unreachable`), with two things added each time it is drawn:
  **Saved texts**, which leads to Saved on this device, and how many changes are waiting,
  "3 changes saved here, sent when you're back". The count is `TargumSync.owed()`, the
  same rows a push would send. The band now takes its direction from its own words, so in
  a Hebrew reader it no longer reads right to left with its full stop first.
- **A text not on this device is dimmed and says so.** Every link to a text on the page
  is marked: "Not on this device", at half strength, and pressing it says "This text isn't
  on this device, so it opens when you're back online." instead of opening the browser's
  own offline page. A text that is saved says "On this device" in leaf. The index this
  page already read is the whole answer; nothing is fetched to find out.
- **Talk and Upload are greyed with their reason**: "Talk needs the connection." over the
  pill, on the conversation's Send and on Ask in a word's card; "Uploading needs the
  connection." on Upload. Each is still in its place, so nothing on the page moves.
- **A word's card says what waits.** A stage pressed with no connection is "Saved here,
  sent when you're back". Where else the word was met is "Where else you've met it shows
  when you're back online.", and it is asked once there is a connection. A word with no
  meaning in the page offers **Look it up when I'm back**. That press is kept in this
  browser and made when the connection returns, from whichever page is open, as the same
  request a tap makes: the same cost, and no new spend. The answer lands in the reader
  that asked, as a tap's would.
- **Back.** On the browser's `online`, everything owed is pushed at once. A page opened
  with no connection first asks who is signed in. A band, "We're back. Sending what you did
  offline.", stands in leaf's wash until the push is answered, then goes. Kept look-ups go
  out in the same moment.
- **Never a word about how long a browser keeps what it saved, and no offer to add targum
  to a home screen** (David, 2026-10-08).

### What is saved is a page of the account's, and it opens with no connection — 2026-10-09

David, 2026-10-08: 'a "Saved on this device" list removes them' (boards OffSavedDesk and
OffSavedPhone). Saved on this device is `/you/saved`, under Your account, and the
connection banner's Saved texts leads to it.

- **Everything on it belongs to this browser.** It lists what is kept, how much room that
  takes and what saves itself. The server is asked nothing, and no person's data is baked
  into the page. It shows two groups as the board draws them. **Saved on their own** lists
  the recent texts and the playlist the reader is in, each with Keep, which moves it to the
  other group. **Saved by you** lists each with Remove. A text that a playlist holds
  appears under that playlist's row, not as a row of its own. The picture is the drawn
  letter, because a picture fetched for this page would be a broken square with no
  connection.
- **Room is the browser's figure**: `storage.estimate()`, "3.5 MB used of about 2.2 GB",
  and the line that the browser sets it. **Ask it to keep them** calls `persist()` only
  when it is pressed, because a browser may answer with a prompt, and a prompt nobody
  pressed for is in the wrong place. It is shown only while there is something to keep and
  the browser has not already agreed.
- **Saving on its own is set here**: recent texts Off, 3, 5 or 10; the playlist you're in;
  and videos With the picture or Sound and text. All three belong to this device.
- **Remove all from this device** stands beside the line "Your words, your place in each
  text and your record stay in your account." Removing a copy loses nothing that was not
  a copy. *(Amended 2026-11-14: offline a copy can be the only one, so Remove and
  Remove all say "Removed · Undo" for a few seconds. Still no confirm.)*
- **A copy kept in parts names what it holds** (David, 2026-11-20; targum-internal#720,
  P2 8). A book of which only the contents page was opened says "Contents only", and one
  with some chapters says "{kept} of {n} parts", counted from the same files the reader
  marks its chapters by. Keep still only changes hands and fetches nothing. The rest of
  the book is saved from the reader's ⋯, where its size, progress and Stop already are.
- **It is the one desk page that keeps itself.** It is fetched once into the cache the
  first time it is opened, or the first time a text is saved (2026-10-11), and the worker
  keeps it current after that. Its query does not
  name a different page. With no connection, a page that was not saved opens this one with
  "That isn't on this device, so it opens when you're back online." The reader can then
  open what they do have. A full device's line in a reader's ⋯ points here, because this
  is where room is made.
- **Kept before the first save, with /connect beside it** (David, 2026-11-20;
  targum-internal#720 P2 5, #721 P2 8). Offline, a reader who had not saved anything yet
  met the browser's own error on this page and on /connect. Now any page opened online by
  a signed-in reader quietly keeps both, once each, so both open with no connection. They
  are targum's own pages, never a text: no reader content, nothing from another site,
  outside the count of texts and never let go by it. /connect is one page whatever its
  query says, as this one is.

### A text is kept for offline by a press, or by being opened — 2026-10-09

David, 2026-10-08: "Offline is automatic plus manual", and in the night's calls, "Offline
video saves the whole video by default, and the reader can change that in settings". The
worker (the entry below) answers what is saved. This is how things come to be saved.

- **Saved on its own.** Opening a text keeps it, once the page has settled. The reader's
  last five texts are kept, and the oldest opened is let go when a sixth arrives. Opening
  a text from a playlist keeps the whole playlist the same way. The number (Off, 3, 5 or
  10) and the playlist switch belong to this device, and are kept in this browser. Opening
  a text that is already kept fetches nothing: it is only marked as opened, and the worker
  has already refreshed the page itself. *(Amended 2026-11-14: opened online, a kept
  text's copy is refreshed whole; see "An offline copy follows its text when opened
  online".)*
- **A book or a series keeps only what was opened** (David, 2026-10-10). A text with a
  contents page is no longer kept whole by being opened: the contents page is kept, and
  each part as it is opened joins it, with the sidecars that part plays and nothing else
  (`/offline.json?part=1`). The last-five rule and the playlist rule are unchanged; a part
  counts toward its text, not as a text of its own. The whole is saved only by Save for
  offline, so the row keeps offering it, with the whole's size, until it is pressed. Saving
  a part says nothing in the row. With no connection, a contents page marks each chapter
  "On this device" or "Not on this device" by the parts kept.
- **Saved by you.** Save for offline is in a text's ⋯, with the room it will take beside
  it before it is pressed, and on a playlist's own page. What the reader saves stays until
  they remove it. A text kept on its own and then saved by the reader is not fetched again;
  it only changes hands.
- **A film saves with its picture**, unless the reader chose "Sound and text" for this
  device. There is no choice at each save. The room the menu shows is the room the reader's
  choice will take: a minute of film is about six times a minute of sound.
- **Five states, in the row itself**: what it will take; Saving for offline, with the
  megabytes so far, a leaf bar, Stop and "Keep this page open until it's saved."; Saved on
  this device, with its size and Remove; "We couldn't save this for offline." with Try
  again; and "This device is full, so we couldn't save …". The last two are lines in a
  card, the error surface of 2026-10-09.
- **Saving stops when the page does.** Nothing is saved in the background, so the line
  asks the reader to keep the page open. A save cut off by turning the page continues from
  where it stopped the next time it is asked: a file already in the cache is not fetched
  twice, and files that no saved text names are swept away once no tab is saving.
- **A card says only what is so.** A playlist's card on the tab says "Saved for offline ·
  79 MB" or "Saving for offline · 4 of 6", and offers no press. The press is on the
  playlist's own page, beside Start.

### A worker keeps what the reader saved, and fetches nothing else — 2026-10-09

David, 2026-10-08 ("Offline is automatic plus manual"; boards OffSaving, OffSaved and
OffOffline): the usage is fifteen to thirty minutes a day, sometimes on a bus or a plane,
and a reader on a plane with no copy of their text has nothing. A reader page already
needs nothing once it is loaded, but the browser had no way to open one again without a
network. targum now has a service worker, `/sw.js`.

- **It is one file at the root, and the one script that is not inline.** (Since
  2026-10-18 a desk page's own files are by address too, under `/assets/`, and the
  worker never answers them; this is still the one script outside that.) A worker is
  named by an address and cannot be baked into a page, so the page policy gains
  `worker-src 'self'`: that one file from this origin, and nothing from anywhere else. The
  hashes still cover every page's own blocks. The worker's own policy is
  `default-src 'none'; connect-src 'self'`.
- **It fetches nothing by itself.** It caches nothing when it installs, fetches nothing
  ahead and refreshes nothing in the background. What is kept is what the page saved: the
  reader's press, or a text they opened that is kept automatically (the next slice). The
  one thing kept beside a text is the Saved page, fetched once on the first save, so a
  page that was not saved has somewhere to open with no connection ("The first save keeps
  the Saved page too", 2026-10-11). The page saves while it is open and stops when it is
  closed. The worker only answers out of what the page saved.
- **It answers three ways, and leaves the rest alone.** Opening a page goes to the network
  first, and the saved copy answers only when the network is not there. The saved copy
  keeps the headers it was served with, so its own policy and hashes come with it, and a
  saved page that opens online is saved again as it is now. *(Not so for a reader from
  2026-10-29, and so again from 2026-11-14: see "An offline copy follows its text when
  opened online".)* A film or a recording beside a
  saved reader answers from the cache in slices, as a 206 for each range asked, because
  Safari opens every film with `bytes=0-1` and will not play otherwise. Anything else is
  never answered by the worker. *(Since 2026-10-19 a film or a recording goes to the
  network first as a page does, and the cache answers only when there is no network:
  Chrome will not join a range the worker made to ranges the network sent, and a film
  opened online broke a few lines in, once the copy kept of the opened text had landed.
  That was the cause of "A film that errors after a picture is loaded again", 2026-10-12.
  Reader QA, targum-internal#464.)*
- **A file is kept under its address without the key.** A reader's own files lose their
  whole query, which the page reads and the server ignores (`?k=`, `?list=`). Every other
  address loses `k` only, because it is the start-up key, a bearer token, and has no place
  in a cache's index.
- **What a text takes is asked before anything is fetched.** `/offline.json?page=` lists
  every page of the text and every sidecar beside them, with their sizes, under the same
  roots and guards as the files themselves. The size can then be shown before anything is
  saved.
- **Signing out takes the saved texts with the words.** `sync.js`'s `clearLocal` removes
  them, for the reason it removes the rest: the next person at this browser is shown
  nothing.
- **No manifest and no "Add to home screen"** (David, 2026-10-08). iOS drops a site's
  storage after seven days without a visit, and that is accepted and never mentioned.
  *(Since 2026-10-27 Add carries a manifest and one line offering Install, for the
  phone's Share menu; nothing else asks. See "Share > targum lands in Add".)*

What it does not overturn: *readers must fetch nothing*. A reader opened off a disk
registers nothing and fetches nothing, and `test_render.py` holds it to that unchanged. A
served reader asks for the worker from its own origin, as it already asked for a word's
meaning behind `canAsk()`.

### Your Progress is a story in three parts — 2026-10-09

David, 2026-10-08 (calmer surfaces, boards Progress, ProgressPhone and Progress{Ru,RuUi,Fr,
It,Yi,Arc} with their phones): Your Progress was every chart the page could draw — the
ledger, milestones, a ladder of ulpan or CEFR rungs, twelve weeks of day squares, the
stages bar, the commonness bars, words saved over time, time and words, and what you knew
of what you read. It is now three parts, in order, under the totals, per language (the
menu's language, as everywhere):

- **The totals band stays**, the one inversion §9 allows: words on your list, words marked
  known, learned on targum, phrases saved, targums finished, days on targum, and — where
  the account keeps a record — words read. **The longest run is no longer one of them**:
  the board has no figure about runs of days, and David's word for the page is "no
  streaks". `charts.longest` stays, for nothing else draws one. **Credits are not on this
  page**: the month's credits moved to the account page, its first panel ("Credits").
  **No "sections finished"**: it means nothing to a learner (David).
- **1 · Where you are: touchstones.** *(Level since 2026-10-28: the texts' own levels rather
  than kinds, no percentages, and the measured level back at its foot — "Your level leads
  with what you can read", above.)* A short ladder of real kinds of text from the
  language's own library — a dialogue, a video, a news article, a short story, a
  novel, a poem (Italian's stories are StoryWeaver's children's books, and are called
  "a children's book") — ordered by
  the catalogue's median measured `difficulty` for each kind; a kind with nothing measured
  in that language is not a rung. The headline names the hardest kind the reader would
  follow, worded by the share of its **running words** whose dictionary form they have
  marked known (the middle text of the kind, so one long book does not speak for forty
  short ones): **95% and up "You'd follow a news article", 90–95% "You'd follow nearly all
  of a news article", 75–90% "You'd follow most of a news article"**; under 75% nothing is
  claimed and the first rung is the place to start. Passed rungs carry a tick, the one
  you are on and the next carry their percentage, and **every rung is a link that opens
  that kind's shelf in the Library** (`/library#see/kind/<kind>`: the See all list, every
  band, that kind). Not a placement (§6): each rung is texts you can open. Under it, how
  much of what you read you knew, month by month (2026-09-27), still said as a count in
  ten — and **absent until there are two months to draw** (three until 2026-10-09; the
  board draws its line from the first two points): no waiting paragraph.
- **The rungs are said in everyday words** (David, 2026-10-09, on the live Italian page:
  "what is a picture book?", "what is a video talk? makes no sense"). The catalogue's
  kind names — dialogue, talk, picture book — are its own; a reader sees "a
  conversation", "a video", "a short story" ("a children's book" for Italian), "a news
  article", "a novel", "a poem", and each headline is written whole per kind so Russian
  takes its case. A rung built on few texts stays a rung.
- **Aramaic gets no ladder** (David, 2026-10-08): wordfreq has no Aramaic list, so every
  Aramaic text measures 0, which is false. Its part 1 says how many Aramaic words are known
  and why there is no ladder. *(Reversed 2026-10-25, David: Aramaic gets a ladder counted
  from our own shelf, and this line stands only until it is built. See "Aramaic climbs from
  Onkelos to the daf", above.)* **Yiddish has no library**, so no ladder either, and its
  part 3 offers Upload and the reader's own texts instead of the Library's.
- **2 · How you got here.** *(Since 2026-10-30 two figures, the days active and the
  words of the period, Week | Month | All time: "How you got here: two figures, the days
  active and the words of the period", above. The weekly chart below is gone.)* Time and
  words (2026-09-20), filtered by period only — Last 30
  days, Last 7 days, All time; the medium chips are gone, the three figures say the
  medium. Under it, **the words you took up, week by week**. The board says "Words you
  came to know, week by week", and nothing records the day a word reached known — only
  the day it was saved — so the chart says what it can truthfully say rather than drawing
  a date nobody kept. Since 2026-10-09 each column is one shade of the stage ramp chosen
  by its height, lighter for fewer and leaf for the most, with no legend row, as the
  board draws it; it starts at the first week with anything in it.
- **3 · What next.** The words still at steps 1 to 3 that the reader keeps meeting — met
  as the card means it, inside a section they finished, in two texts or more — with
  "Practise these words" to the Words page; and texts at their level now, 90% of their
  words known and up, the Library's own Read it now measure so the two pages never
  disagree about a text, the nearest to the line first, with "More in the Library".

What this retires on Your Progress, and only here: the milestone chips, the ulpan and CEFR
rung ("A language with CEFR levels shows them", 2026-09-13 — the ladders stay in
`charts.js`, where the Library's first-visit seed still reads the ulpan), the day strip,
the stages bar, the commonness bars and the words-saved line. What it keeps: every figure a
real count (§6), nothing on the page spends, a fall in the reading line is still said
plainly and never in clay, and nothing names a current run of days.

### The mockups win on Your Progress — 2026-10-09

David, 2026-10-09, on the deployed page after targum#671 ("does not match the mockup"):
where the calmer-surfaces boards and this document disagree, **the boards win**. On Your
Progress (boards Progress and ProgressPhone) that means, and this page only until the
shared shell follows *(it followed the same day: §12, "The boards are the desk", 2026-10-09, makes the column, the
title and the tinted pills every desk page's)*:

- **The column is the board's 1248px** at a 1440 window: `73.75rem` with its gutters at
  the desk's clamped rem, against the desk's `62rem`. The bar's row, the title and the
  foot stand in the same column.
- **The title stands on the desk**, under the bar rather than inside it, in the reading
  face at **34px (`1.9375rem`, a step added to the scale for page titles and the board's
  big figures)**, weight 500. Section titles stay `1.5rem` serif.
- **The totals are the board's seven**, labelled as it labels them — "words known",
  "learned on targum" — with known and finished in the stage ramp's sage
  (`--step-2` mixed on ink), learned in sun and phrases in a lilac mixed from
  `--iris-bright`. A figure of nought is still drawn, and still takes no hue.
- **The period filter is three tinted pills**, the chosen one filled teal. §4 keeps a
  chosen filter in quiet ink everywhere else; here the board's teal wins.
- **Time and words are three serif figures** *(two since 2026-10-30, listening and
  watching added together: "How you got here: two figures, the days active and the words
  of the period")* at the title's size, all three drawn
  whenever the account holds any record in that language, a nought said as "0 min".
  The record is read wherever it exists: a box that has stopped keeping new events
  (`TARGUM_EVENTS` off) still shows a reader what was kept while it was on.
- **What next is the word, its meaning and "met in N texts"**, and a text's title alone
  with its share known. With no word met twice the half says so in one quiet line.

### The five stages are one control, on every card — 2026-10-09

David, 2026-10-08: "why don't the word cards show the stages of learning?" A word is never
just Known or Learning. targum has always had five answers (`vocab.js` `steps()`: 1 Just met,
2 Getting there, 3 Nearly there, known, and ignore — "A name or a number"), but they were
drawn as five loose buttons with the pressed one in the accent, the name under them said
"2 · getting there", two of the reader's phrase cards had no name at all, and What to work
on asked "I know this" or "Still learning" instead.

- **One segmented control on the knowledge ramp**, wherever a stage is asked: four
  segments joined — 1, 2, 3, known *(named New, Learning, Almost, Known on their own
  steps of the ramp since 2026-10-21: "The scale reads by name and colour")* — the current one filled with its step of the ramp
  (§12, "The knowledge ramp climbs to leaf"), known in leaf with paper text, the rest
  outlined; ignore after a gap as a quiet word. On a phone each segment is a thumb tall.
  This retires the accent fill for a pressed level (2026-08-28): the ramp says which step
  a word is on, and the accent said only that something was pressed.
- **On cards the stage's own name is written under it**: "Getting there", "Known" *(Still learning, Known since 2026-10-21)*,
  "Ignored: a name or a number" — every card, the reader's phrase cards included. Dense
  rows (the list beside the text, the Words table) carry the control without the name.
  *(The Words table names it in a column of its own since the same day: "Your Words is
  one table and a practice card".)*
- **What to work on asks for the stage**, not "I know this" / "Still learning": known
  takes the word or phrase off the fold, as before; any other step is written as pressed
  and passes it over for the sitting; pressing the step it is already on passes it over
  and writes nothing. "Still learning" stepped a word down one; the reader now says which
  step. A line the conversation corrected keeps its two answers: a sentence has no stage.
  *(The fold is gone since the same day, its words gone over on the practice card and a
  corrected line answered on the record: "Your Words is one table and a practice card".)*

### Your Words is reached from Your Progress, by stage — 2026-10-09

David, 2026-10-08 (calmer surfaces, boards WordsDesk, WordsPhone and Words{Ru,RuUi,Fr,It,
Yi,Arc}), and his note on the same day: a word is never just Known or Learning. Your Words
and Your Phrases were "behind the account" (2026-09-11), with a select for the stage, six
columns and a way back to Your targums at the foot. They now read as the next step from
Your Progress's "Practise these words", one language at a time, the one the menu is on:

- **A head**: "← Your Progress", what the list adds up to in this language ("4,796 on your
  list · 3,162 known · 131 learned on targum"; Aramaic's says its list is kept apart from
  the Hebrew one), and **Words and Phrases as tabs** with their counts, each its own page.
  The phrases no longer stand under the words on /words (2026-09-11 put them there):
  they are the Phrases tab. The way back to Your targums at the foot goes: the nav
  already has it.
- **The stage is chips, not a select**: To work on (steps 1 to 3, where it opens), Just
  met, Getting there, Nearly there, Known, All *(New to you, Still learning, Almost known since 2026-10-21)* — the step names the control itself uses
  (`vocab.js` `steps()`), and the choice remembered in this browser. *(Ignored follows
  All since 2026-10-11: "An ignored word can be taken back, and found under Ignored".)*
- **Every row carries the five stages**: the same control the card has, pressed in the
  row without opening the card. The table is four columns — the word (its dictionary form
  under it where they differ), the meaning, the stage, when it was kept. "How common" and
  the dictionary-form column go: the board has neither, and the form was mostly empty.

Not built here, and left for later: the board's "Met in" column and "Met often" chip
(they need the met counts per word, which only Your Progress asks for today), its
practice card ("One word at a time, in a line you've read"), French's pronunciation and
false friends on rows, Russian's case notes, and Aramaic's Hebrew counterpart. *(Built
the same day, all but the last: "Your Words is one table and a practice card", below.)*

### Your Words is one table and a practice card — 2026-10-09

P6 of the polish plan, after "The boards are the desk" and "The desk's controls are one
layer" (the same day), on boards WordsDesk, WordsPhone and Words{Ru,RuUi,Fr,It,Yi,Arc}.
The page drew the words still being learned twice — What to work on over the table
(targum-internal#103), and the table's own To work on — and none of what the board puts
beside a word. Now:

- **One card holds the list**: Words and Phrases as tabs with the find field in its
  head, the stages as tabs (To work on · New to you · Still learning · Almost known · Known
  · All, named so since 2026-10-21, and Ignored since 2026-10-11), then **Met often**, pressed on and off apart
  from them, and one table — the word, its meaning, **Met in** (how many texts), its
  stage by name on the ramp's
  colour, and the five stages — with "Most met first" and Show more at its foot. On a
  phone each word is a row: the meaning and the word, the stage and "met in N texts"
  under them, the stages a thumb tall. The exports are quiet links at the end of the
  head ("Export as an Anki deck", CSV).
- **Practise these** stands beside it (first on a phone): the words still being learned
  that the reader met most, ten at most, each in a line from a section they finished,
  the word marked, what it means, the line's translation, the five stages with the
  stage's name, Next word and Coming up. On a phone it asks "What does it mean here?"
  and shows the meaning on a press, as WordsPhone draws it.
- **The data is the reader's own and is free.** `/account/words` counts the texts a
  word was met in the way Your Progress and the card do — inside a section the reader
  finished (`occurrences.texts_met`) — and finds each line in `meetings.json`, read off
  the annotation a build already wrote and cached beside it like `occurrences.json`. No
  model, no fetch, no re-annotation; signed out, the table stands without the column
  and the card.
- **What a row says beside its meaning, per language, where the data exists**: French,
  how the word is said and the English it is a false friend of — each behind the switch
  the reader's card is behind (`TARGUM_FRENCH_IPA`, `TARGUM_FALSE_FRIENDS`), the false
  friend only read into English; Russian, the case it is mostly met in ("Often in the
  instrumental: рукой", at least three meetings, one case at least half of them, never
  the nominative), and "Here: genitive" on the card. **Aramaic's Hebrew counterpart is
  not drawn**: no build aligns an Onkelos word with the Hebrew word it renders, and a
  counterpart guessed from spelling would be a card that lies. *(Reversed 2026-10-25,
  David: it is drawn from an alignment held to a floor, and never from spelling. See
  "Aramaic climbs from Onkelos to the daf", above.)*

Where this goes past the boards, or departs from them, deliberately:

- **The fold is gone, and with it its door into the conversation** ("Practise these
  words", which wrote a line for the chat). The practice card is the board's answer to
  the same question, and two "Practise these" on one page would be the duplicate this
  removes. Its phrase half goes too: a corrected line still to go over carries its "I
  know this" on the record under Your Phrases, where every corrected line already
  stands; a kept phrase is staged on its card, as before.
- **The table's rows say their stage's name**, where "The five stages are one control"
  kept dense rows to the control alone: the board draws a Status column.
- **Kept goes**: the board has no date column. The CSV still carries when a word was
  kept.
- **The card has no ▶**: a line read aloud is a voice bought per line, and this page
  spends nothing.


### The Library stands on the ground — 2026-10-09

P5 of the polish plan, after "The boards are the desk" and "The desk's controls are one
layer" (the same day), on boards Library, LibraryPhone, SeeAllDesk, SeeAllPhone,
LibraryTanakh and SubFromLibrary. The Library drew everything inside one panel — tabs,
search, filters, the Tanakh's door and the shelves — and See all was every text on one
page (31,354px of desk), under a sentence, eighteen subject chips, a fold of filters and a
Rows/Table switch.

- **The search, the doors and the shelves are on the ground.** The search is its own field
  under the title; under it "Browse by kind:" and a pill a door — Tanakh (the map), News,
  Video, Books, Weekly portion, Mishnah — each the address of a place the page already
  answers (`#see/kind/<kind>`, `#bm/<door>`). **Jewish texts** closes the row: the All
  texts / Jewish texts tabs are gone, and the door is how the rest of the tree is reached.
  Books is the novels and the stories together.
- **A shelf is five cards** on the ground, each on the card's paper with its picture, its
  kind and length, its title and how much of it the reader knows — always, saying "Not
  measured yet" where nothing is — under the shelf's serif head and See all. A phone draws
  two of them side by side.
- **See all is one card holding a table** (board SeeAllDesk): the way back, the list's
  name in the serif with its count ("All Hebrew texts 720", or "A stretch" with its range),
  the search and two menus — Kind, Language — then heads that sort it (Text,
  Length, % known), a row a text, and at the foot "50 of 720 · % known, high to low" and
  Show more. **Fifty rows a page.** A row is the picture, the Hebrew title with its English
  beside it, its kind and whose it is, the catalogue's sentence, its length **in words**
  (a recording in minutes), and how much is known over a bar. Before any word is marked,
  "% known" sorts by the texts' own words and the foot says "easiest first".
- **The menus are the desk's own**, a pill and a short list, never a native `select`.
- **What the boards do not draw is gone**: the subjects, which Hebrew, the media, the
  length and the level-by-rare-words filters, the Rows/Table switch, the explainer line,
  the Newest sort, and the Level and Kind columns. A view that kept one of those filters
  lets it go rather than narrowing the list with nothing on the page saying so.
- **Subscribe is on a Library row** where the catalogue can name what it would be: a
  weekly portion is the weekly portion, and a collection whose file names a YouTube
  channel (`"channel"`) is that channel, through `TargumSubscribe.button`. Once a list:
  on a collection's row and not its members', and in the portions' trail rather than on
  fifty-four rows. Only for an account (`/readers` says `signedIn`).
- **The Tanakh map's head is the board's**: תנ״ך beside the title, Map and List of books
  at the end of its row, this week's portion and its chapters at the end of the year's
  strip, and the sentence the shading adds up to under the legend rather than over the map.

This amends "The Library is shelved by how much you'd follow" (See all kept "every filter,
sort and shape it had"; it keeps kind, level and language) and "See all says what each
text is" (the two shapes are one table now).

What it does not overturn: nothing on a shelf or a row spends; the band is still the
reader's own known share; a text that is not built is still a press that asks first; and
the search is the one search, as "One search, everywhere" has it.

### See all says what each text is — 2026-10-09

David, 2026-10-08 (calmer surfaces, boards SeeAllDesk and SeeAllPhone): "Library See all =
compact rows", each with the text's description. The list behind a shelf's See all was a
grid of cards (2026-09-17) that said a title, its English, its kind, length and hard words,
and how much of it the reader knew, and nothing about what it was. A learner choosing
between two Hebrew titles they cannot yet read was choosing blind.

- **The browsing shape is short rows, one text a line**: the picture, the title with its
  English beside it, the kind, length and hard words, **the catalogue's own sentence about
  the text** (its blurb, in the reader's language where the catalogue has one, English
  otherwise and marked so), clamped to two lines, and at the end how much of it they would
  follow ("82% known", over its bar), in leaf only where it is Read it now. Hairlines
  between rows and §8's row wash under the pointer, inside the panel, rather than raised
  cards on it.
- **The two shapes are called what they are**: Rows and Table (they were Cards and List).
  *(One table since "The Library stands on the ground", the same day.)*
  The table is unchanged and still sorts by its headings; the stored choice keeps its
  old values.
- A collection is a row with its caret in the picture's column; the Beit Midrash's doors
  keep their grid.

What it does not overturn: "Cards for browsing, the table one press away" (2026-09-17) in
everything but the drawing — browsing is still the default and the table still one press
away; and nothing is invented where the catalogue has no blurb.

### The Tanakh map is a door in the Library — 2026-10-09

David, 2026-10-08 (calmer surfaces, boards LibraryTanakh and PartsTanakh): "Tanakh map
lives in Library › Tanakh door, not on Progress." The map (2026-09-28) was reached from a
line on Your Progress and lit Progress in the nav; a reader looking for Genesis looks in
the Library, and Your Progress is becoming where you are, how you got here and what next.

- **The Library's Hebrew shelves open with a door to it**: תנ״ך, Tanakh, "Every chapter on
  one map", a pill in the desk's teal at the head of the shelves (the board's row of doors,
  of which this is the first; the others come with search). The Beit Midrash's Tanakh
  door still leads on to it too.
- **On the map the nav lights Library**, and a trail above the heading says
  "Library › The Tanakh", the Library's name the way back. Under it, Map and List of books:
  the second is the Library's own list of the books, behind the Beit Midrash's Tanakh door
  (`/library#bm/tanakh`).
- **The year of portions is a card of its own above the map**, as the board draws it,
  rather than a strip inside the map's card.
- **Your Progress no longer links to it.**

What it keeps: the address (`/tanakh-map`, and `/tanakh-map.json` for the shading), the
ramp, the Aramaic treatment, this week's ring, the read-through check and everything else
"The Tanakh map is the knowledge ramp" (2026-09-28) says. A book's contents page (board
PartsTanakh, "Library › Tanakh › Torah") is the parts slice and is not built here.

### The Library is shelved by how much you'd follow — 2026-10-09

David, 2026-10-08 (calmer surfaces, boards Library, LibraryPhone, SeeAllDesk and
SeeAllPhone): "everything is way too busy and it's hard to find anything". The Library
opened on one list, narrowed to a band it chose for the reader; it opens on shelves now,
one for each band, and the list is behind each shelf's See all. This amends "The library
is browsed, not looked up" (2026-09-17).

- **Three bands, each a shelf, in this order: Read it now (90% of a text's words known
  and up), A stretch (75–90%), Hard for now (under 75%).** The cutoffs were 85% and 65%
  while a band was a filter over one list; as the names of shelves they say what a reader
  will find, and a text known at 80% is not read "now". The measure is the one the band
  already used: the share of the text's words this reader knows, the text's own hard-word
  share until they have marked any (said once, above the shelves), and the rung named on
  arrival until their words have one. *(Since 2026-11-01 the share is of running words
  and A stretch is 80–90%: "The Library's bands count running words".)*
- **A shelf is the nearest texts first, one from each collection**, up to ten: a hundred
  scenes or an author's thirty-nine stories are one place to start, so they are one card.
  The next scene leads Read it now with its Start here, which replaces opening a first
  visit's list on the Scenes. A band with nothing in it is not a shelf, so a reader who has
  marked a dozen words meets Hard for now with the nearest texts first, rather than a list
  that had to widen itself to be worth showing.
- **targum's own playlists are a shelf**, after A stretch: the swipe sets with something
  built on the shared shelf, each the first four of them as one picture. Pressing one is
  Open on Your targums' Playlists tab: a copy of the set in the reader's playlists, and its
  first text. Nothing is built and nothing spends.
- **See all is the one list, under that band**, with every filter, sort and shape it had
  *(kind, level and language since "The Library stands on the ground", the same day)*,
  and "← Library" back to the shelves. A band there is exactly itself: "a step up" no
  longer includes what can be read now, which has its own shelf. A search typed over the
  shelves opens the whole list, unbanded *(until 2026-10-09: it opens the one search now)*. `#see` and `#see/<band>` are addresses; a text's
  own and `#bm` open what they always opened.
- **The search box and its fold stay as they were** until search has its own slice; what
  the fold narrows, the shelves narrow too. *(The box is the one search since
  2026-10-09, opened held to the Library — "One search, everywhere".)* The Weekly portion stands among the shelves,
  not over a See all list.
- **Every picture in the Library comes through `?drawn=1`** ("Every text has a picture",
  2026-10-08), on the shelves, the cards and the table: the Library draws no letter of its
  own any more. A collection still has its caret rather than a picture.

What it does not overturn: one list, never two rooms; a band never applies inside the
Beit Midrash; "at my level" is the reader's known share and not the text's difficulty; and
nothing on a shelf spends, as nothing on a card did.

### A subscription is the account's, and what it brings comes under Continue — 2026-10-09

David, 2026-10-08 (the calmer-surfaces boards SubsTab, SubDetail, SubHome, SubConfirm,
SubCapped and SubMail), building the Subscriptions tab that "Your targums has tabs" left
for this slice. "Following" was a fact about a browser (`targum:follows`), mirrored to an
address-keyed `follow` row for the mail. It is now a row on the account.

- **Five things can be subscribed to.** targum's series (the weekly, the weekly portion,
  each learning cycle) and news — a topic across the papers targum reads, or one outlet —
  for free; and a YouTube channel or a podcast, which is the subject of the two entries
  below. Subscribing happens on a series' own page, on a Library row, and from a
  conversation or the connector, offered there and confirmed on targum's page. **Not at
  onboarding**: the arrival asks nothing about it.
- **What a subscription brings comes under Continue, marked New**, ahead of what the
  reader opened, and in the one mail a day (below). A series' instalment and a channel's
  video that got itself ready open as texts; a news article arrives as a link, and its
  press is the Upload page with the address already in the box, as the connector's text
  card does it — free to look at, built only on that press.
- **Pause stops both the building and the mail.** On Resume, whatever came out in the
  meantime is listed on the subscription's page with a press each, and is never built by
  itself. **What came out before subscribing** is listed the same way. Neither is "missed":
  a past instalment is marked Read or Started, or not marked at all.
- **The tab is a table of them** — each with its newest item, how often it comes out and,
  for a channel or a podcast, the month's credits against its cap — sorted into All,
  Series, News, Channels and Podcasts, and **each has a page of its own**, `/subscriptions/
  <id>`: its items newest first, its cap, Pause and Unsubscribe.
- **Every existing follow carried across** to its account, once, with its stop token, so a
  link in a mail already sent still stops it. The weekly's anonymous subscribers
  (`/weekly/subscribe`, no account) are left exactly as they are.

What it does not overturn: nothing a series or a news topic brings spends; the reader's
own press is still the only way a link becomes a text; a subscription is never a feed that
tops itself up for reading's sake — it brings what its source put out, once.


### A channel or a podcast is subscribed to, never built from its address — 2026-10-09

`video/youtube.py` refuses a channel address with "a channel is somebody's whole shelf",
and "A playlist is swiped, and one press takes the set" (2026-09-23) kept the refusal as
the harvest guard: an address names somebody else's list. David reversed it for one door
on 2026-10-08: **a channel address — and a podcast's feed — is accepted only as a
subscription.**

- **Only going forward.** A subscription builds what the channel or the podcast puts out
  *after* the reader subscribed, one item at a time, each as it comes out. Its back
  catalogue is listed with a press each and never built in bulk; there is no "build the
  channel".
- **Every build is still one item through `Library.claim`.** Each new video or episode is
  a `job` row of its own, of kind `subscription`, made the way a pasted link's is
  (`Library.prepare`), priced, and claimed through `Library.press` — the plan's credits and
  the box's ceiling exactly as for any build — then settled to what it spent and released
  if it fails. There is no second path to the rails and no second counter.
- **The other doors still refuse.** `quote_build`, `quote_set`, the Upload page and a
  playlist still take one video at a time; a channel address pasted there is still told
  so. The subscription's confirm page is the only place the address is read as a channel.
- **Fetched the way a pasted video is.** Through the residential proxy and the token
  minter, with no ceiling on the proxy's gigabytes (David, 2026-10-08). New uploads are
  found with the Data API key `video/discover.py` already holds, a podcast's episodes from
  its feed (`audio/episode.py`), and nothing is scraped.
- **Private, as every import is.** A video a subscription built is the reader's own text,
  never the catalogue's (#126), and never trains anything.


### A monthly cap is the second press that lasts — 2026-10-09

"A scope is a press that lasts" (2026-09-22) made one standing consent: the `chat` scope,
under which `record_turn` spends without a card. A channel or a podcast that builds by
itself needs a second, and this is it, said before any of it is built.

- **The cap is set once, on targum's own confirm page**, in credits a month for that one
  subscription: 30, 60, 120 or 240, **60 by default** (an hour), with what a new item
  usually uses and how many that is. The press on Subscribe is the consent. It is changed
  or stopped on the subscription's page and nowhere else; Pause and Unsubscribe stop it at
  once.
- **Inside every rail that already exists.** An item builds only if its credits fit the
  month's cap *and* `Library.claim` passes it — the plan's credits for the month and the
  box's ceiling, unchanged. The month's use is read off the subscription's own job rows
  (`SUM(length)` since the 1st), so there is still one ledger. A refusal is not an error:
  the item waits, says until when, and goes on its own when the month turns or the cap is
  raised.
- **The reader hears about it once.** The first item that waits is in the next day's mail
  with "Raise the cap"; others that wait with it are not mailed again.
- **The model never sets a cap.** `quote_subscription` returns a link to the confirm page
  and nothing else; the cap is chosen there, by the reader. Nothing over MCP subscribes,
  raises a cap or resumes a subscription.
- **Paid plans only**, behind `TARGUM_PLANS`: a free account may subscribe to series and
  news but not to a channel or a podcast. With the switch off, as it is until a payment
  provider is chosen, everybody may. *(2026-11-15: the switch goes on with open signup,
  so a new sign-up on Free may not, and a comped account on Plan may; see "Signup opens
  before payments, and the beta is comped to Plan".)*

What it does not overturn: a build a reader asks for is still quoted and pressed; the
`chat` scope stays the one standing consent a host can hold; and a cost is still credits,
never money.


### Everything new comes in one mail a day — 2026-10-09

"Mail is drawn, and fetches nothing" (2026-09-27) said **daily series are not mailed**,
because a mail every day is the ping a reader deletes an app over, and `series.mailed()`
kept the cycles out. David reversed it on 2026-10-08, and the answer to the ping is the
bundle: **one mail a day, with everything new** from every subscription — the daily cycles
included, a channel's video that got itself ready, the news topic's articles as links, and
an item waiting on its cap.

- **One mail, not one per thing.** Nothing new, no mail. The weekly keeps its own Monday
  mail and is not repeated in the daily one; an account subscribed to nothing but the
  weekly gets nothing more than it did.
- **A list, and it says so**: `List-Id`, `List-Unsubscribe` with RFC 8058's one-click
  `List-Unsubscribe-Post`, which stops every subscription the mail carries, and under each
  subscription in the body its own Unsubscribe. A paused subscription is left out.
- **Drawn as every mail is**: the app's palette, nothing fetched, light only, and each
  title in its own language's face.

What it does not overturn: the weekly's Monday mail and its anonymous subscribers; no
counts, no streaks and nothing urgent in a subject line.


### A third card, the offer — 2026-10-09

"A card in someone else's chat" (2026-10-06) allowed two cards, a text and a build, and
said a third needs an entry here. This is it: **one offer card** for both things a model
can offer a reader but never press — a set (`quote_set`) and a subscription
(`quote_subscription`, new, under the `chat` scope).

- **What it says.** For a set: its name, each text with its length and credits, the
  total. For a subscription: the channel, podcast, series or topic, how often it puts
  something out and what one usually uses, and that the cap is chosen on targum.
- **One door, to targum's page** — the set's press page, or the subscription's confirm
  page — saying Confirm. It is drawn as the other two are: chrome, the host's theme,
  nothing fetched, no tool asked for, and **it never presses**.
- **The model is told less**: one line, and the link on a line of its own, as every quote
  already says.


### The end of a playlist offers a set picked for the words just met, confirmed on the card — 2026-10-09

David, 2026-10-08 (calmer surfaces, boards PlaylistEnd and PlaylistEndPhone;
targum-internal#435). "The end offers more, once" (2026-09-23) promised a next set "chosen
for the words just met", and what was built chose it the way `suggest_next` chooses, the
gentlest texts first, and sent the reader to `/set/<id>` to press. Both change.

- **Picked for the words just met.** The words met across the playlist that the reader
  has not marked, or has at a learning stage (1 to 3), are the ones to meet again. Every
  library text in the playlist's language that the reader would follow — three words in
  four or more known, by the catalogue's own index — is ranked by how many of those words
  it repeats, then by how much of it they know; the first five make the set. Nothing
  just read, or finished in the last weeks, is offered. It is free and local: the index
  is already beside the catalogue and no model is asked. Where there is no index, or
  nothing within reach repeats a word, it falls back to the gentlest texts, as before.
- **Confirmed on the card.** The card names each text with its length, how much of it
  is known and its credits, says the total, and Confirm claims the whole set there and
  then: the same press as `/set/<id>`, through `Library.claim_set`, all or nothing.
  "Change what's in it" still opens `/set/<id>` to untick. Confirmed, the card says the
  set is getting ready and where to find it; a set already confirmed says so instead of
  asking again.
- **The words met, and no figures.** The card shows the words, each with its meaning
  where the text's glossary has one, and the count of them, new first. The four figure
  tiles ("The finished box is three figures", 2026-09-25, as a playlist added them up)
  are gone from it: the words are the only number at the end, as the 2026-09-23 entry
  said.
- **Byline.** A next set targum picked reads "From targum"; a set an assistant made over
  the connector still reads "From an assistant".

What it does not overturn: the end offers once and never refills; the press is the
reader's own on targum's page, never a model's; a quote is information.


### A language wears how far along it is — 2026-10-09

David, 2026-10-08 (calmer surfaces, boards LangMenuDesk and LangMenuPhone): every
language in the top bar's menu, and the one the menu is showing, wears a small badge —
**Hebrew Beta; Russian, Italian and French Alpha; Aramaic and Yiddish Experimental** — and
nothing more. No line says what the words mean. It replaces "experimental" on every
language but Hebrew in that menu, which said the same of a Russian shelf of 268 texts and a
Yiddish one with none. The first-run language choice is to wear the same badges when its
own slice is built.

- **One hue a badge, at a wash, the text at its working cut:** ink-soft on raised paper
  for Beta, iris for Alpha, clay for Experimental. This departs from §4 on purpose as the
  drawn tiles do: clay is cost and errors, and here it says "least far along". The word
  carries it too, so no badge rests on colour alone.
- The list was one table in `lang.js` (`STATUS`) until 2026-10-12; it is `stages.DECLARED`
  now, checked by a test. See "A badge is a promise, checked" below. A language not in it
  wears nothing.

### A badge is a promise, checked — 2026-10-12

David, 2026-10-11 and 2026-10-12 (targum-internal#445, and the research in
targum-internal `research/hard-spots-2026-10-11`): the badge above was a list typed by
hand, and on the day it went in it said Alpha of a French shelf with 14 texts while a
second table in `translate/prompts.py` called the same languages "R&D" and Hebrew
"alpha". Two words for the same thing on two surfaces, and neither one checkable. This
entry makes the three words promises to the reader, in order, and makes a test keep them.

- **Experimental:** we read it and translate it. Nothing else is promised. Everything
  below Alpha wears it, shelf or no shelf; the menu shows the word and nothing more.
- **Alpha:** the learning loop works, and a person has checked it. Every word has a lemma
  above its floor; there is a ladder of levels; the chat talks it; a voice reads it; the
  shelf holds texts and recordings at every level a learner sits at, A1 to B2; David has
  read ten texts end to end as a learner and filed what was wrong; a known-issues list
  exists; and **every hard spot on the language's list is covered**, which means all three
  of computed per word or line, shown on a card or in a lens, and measured against gold
  with a floor in `evals/floors.json`.
- **Beta:** what we would let a stranger pay for, unattended. Alpha plus a bigger shelf
  with a second medium and a feed that grows by itself; the box building a new text with
  no laptop in the loop; chat evals in the language with floors; **a practice for every
  hard spot** in What to work on; and nothing a paying reader would call a blocker.
- **The hard-spot lists are ranked by the research**, five to seven a language: Hebrew's
  root and binyan first, Russian's cases with their governing preposition, French's
  gender, Italian's gender and agreement. Yiddish has no list yet and stays Experimental.
  *(Until 2026-10-25 this said a language nobody here can read (Yiddish, Aramaic) has no
  list. David dropped that rule the day Aramaic got a reader, and Aramaic's seven are in
  "Aramaic climbs from Onkelos to the daf", above.)*
- **The shelf is counted on the library's own ruler**, which places a text on three
  levels by hard-word share and sentence length, and the floors are stated in CEFR by a
  mapping said rather than measured: A1 is a text meeting the Easy spec in full, A2 the
  rest of Easy, B1 Simplified *(2026-11-15, targum-internal#728: A1 is Easy's two
  ceilings and short, both floors dropped for placement; see "A1 is Easy's two ceilings
  and short")*, and **Native is one level, B2 and up**, until there is a
  better ruler than a median nobody measured. The floors were set on 2026-10-12, once the
  difficulty sweep had measured the catalogue, just under Hebrew's thinnest level for
  Beta (90 texts and 35 with a recording at every level) and at two fifths of that for
  Alpha (36 and 14). *(Superseded for the texts' own levels on 2026-10-29, "Your level,
  v3": Native is split into B2, C1, C2 and Past C2 by the vocabulary a text needs. The
  floors still read B2 and up as one level, the sum of the four.)*
- **One table, one test.** `stages.DECLARED` is the claim, written into every page as
  `window.TARGUM_STAGES` and read by the menu, the palette and the arrival; `tests/
  test_stages.py` fails when a claim outruns the facts in the code, the committed evals
  and the committed shelf snapshot. A promotion is a commit to the table; a regression
  anywhere fails CI. `targum stages` prints the same table with the shortfall in words.
- **Hebrew keeps the Beta it wore, by decision and with a date.** Under the letter of the
  rule it is Experimental today: one of its seven hard spots (governed prepositions and *et*) has
  no gold to measure it against, no read-through is on record, and no practice exists.
  The other six were measured against the IAHLT treebanks the same day and have floors. It is the
  language targum was built for, read by its alpha readers since August, and the word
  stays while the measurements, the record and the practices catch up (`stages.KEPT`,
  review 2026-12-31). The test prints what the kept word still owes instead of failing
  on it, and nothing else may be kept without an entry here first. **Nothing earns Beta
  on the day**, and Russian, Italian and French go to Experimental.
  **Hebrew earned it on 2026-10-14** (David): the ten texts read end to end and the
  known-issues list read clear of blockers went on record, and `KEPT` is empty. From
  then on Hebrew's Beta fails CI like any other claim, including when the reading for
  blockers is more than 45 days old.
- The per-language record (read-through, known issues, the list with its evidence) lives
  in targum-internal `languages/<code>.md` and `known-issues.md`. **Since 2026-10-13 its
  dates are facts** (`stages.RECORDED`, David): the read-through names its ten texts and
  the date its findings were filed, the list has the date it was drawn up, and the reading
  for blockers has a date that goes stale after 45 days, each pointing at the
  targum-internal commit that holds it. The substance stays private; the test checks the
  record is there, complete and fresh. Until then these three were false by construction
  and no language could earn Alpha, whatever else was true.
- **The second medium is video, counted** (2026-10-13). It had been read off recordings,
  which are mostly texts read aloud, the same text in another sense. `targum stages
  --measure` now writes each language's videos into the snapshot.
- **The floors count the modern ladder** (David, 2026-10-25; "The floors count modern
  Hebrew" above). A level's texts are modern texts: Hebrew's Tanakh is a row of its own,
  and revival, rabbinic and medieval Hebrew are counted and reported but held to no floor.
  Hebrew's B1 held 53 such texts against 90, so its Beta is **kept** again from that day,
  under that entry's name, until the first generated modern B1 tranche lands. On
  2026-11-16 the box's measure showed B1 clear, and the kept Beta stands on A2 instead
  (that entry's dated line).

What it does not change: the badge's colours and placement above; the five word stages;
what the chat may spend; the *into* languages' two words on the upload page, which are not
a badge.

### Past Beta, the badge drops — 2026-10-14

David, 2026-10-14, the same day Hebrew earned Beta on the facts (targum#803): "A badge is a
promise, checked" ordered the words Experimental, Alpha, Beta and then no badge, and said
nothing about what earns the last. This entry says it. The promise past Beta is **depth**:
a serious learner does not reach the edge of the language in targum, from the first
sentence to a C1 newspaper and the Torah portion, in reading and in writing. It is a
promise about what targum covers, not a measured learning effect; measuring that a hard
spot was learned (targum-internal#442) stays open and is not a gate.

A language drops its badge when all of these hold:

- **Everything Beta asks**, still true.
- **A longer hard-spot list, covered in both registers.** Hebrew's seven become eleven:
  pronoun suffixes (שלו, אותך, לפניהם), weak roots (פ"נ, ע"ו, ל"ה), the vav-consecutive
  (ויאמר is past), and idioms and fixed phrases (בכל זאת, על אף). "Covered" means what it
  means for Beta, in **modern and Biblical** text each. A spot may be declared modern-only,
  or Biblical-only, with the reason written beside it; governed prepositions are the
  expected case, because Biblical text carries almost no syntax (199 of 20,753 tokens of
  Genesis). Rabbinic Hebrew and liturgy are not required.
- **The chat corrects writing on every spot writing shows** (targum-internal#441): a recast
  only of an edit the analyser confirms, one per turn, asking for the line back, with a
  precision floor per spot in the chat evals. Nikkud and stress are exempt, because typed
  Hebrew carries neither.
- **B2 and C1 are two levels.** "Native counted as one level" ends: the library's own ruler
  gains a cut between B2 and C1, measured on the text (hard-word share, sentence length and
  the like), and the Beta floors (90 texts, 35 recordings) hold at A1, A2, B1, B2 and C1.
- **Five people other than David used it for four weeks**, each finishing sections in four
  different weeks. Friendlies count. This line is earned once and recorded with its dates,
  like the read-through; it is never re-tested. Every other line stays live in CI, and a
  regression puts the badge back.
- **The evidence is other readers'.** David's read-through belongs to Alpha and Beta; it is
  not a line here.

Hebrew aims to drop its badge **by Launch, 2027-03-04**. If it has not, Launch keeps its date
and Hebrew launches wearing Beta. The work goes cheapest first: the vav-consecutive (OSHB
already marks it, `annotate/scripture.py` already reads it), pronoun suffixes, weak roots,
the B2/C1 cut, the chat's corrections, and idioms last, because they are the hardest to
find gold for. Nothing here changes Russian, Italian or French, which have not reached
Alpha. Cards: targum-internal#448 (the stage) and #449–#454.

### Listening plays on by itself, and reading still waits for a swipe — 2026-10-09

David, 2026-10-08 (calmer surfaces, boards PlaylistSwipeDesk, PlaylistSwipePhone,
PlaylistLock, ReaderPhone and ReaderTheatreEnd; targum-internal#434): a playlist is the
queue. "A swipe is a press" (2026-09-23) made every item wait for a hand, and a phone in a
pocket has no hand on it: it stopped at the end of each item. This amends that entry for
one case, listening, and keeps it for the other, reading.

- **Listening is the screen locked, targum behind another app, or Play on.** When an
  item's recording plays to its end then, the next item's recording starts by itself.
  Play on is a switch in the playlist's own line, kept on this device and off until a
  reader turns it on; with it on and the screen in front of them, the end of a recording
  moves to the next item the way a swipe does. Without it, the end of a recording with
  the screen on waits, as before, for a swipe, the arrow, the wheel or Next.
- **One player across items.** A locked phone does not load a page and start it, so the
  item that ended hands its player to the next item's recording and keeps it: one
  player, one entry on the lock screen. Coming back to the screen, the page shows what it
  showed, and its line says what is playing now, with a press that opens that item
  where the voice is. A video's sound plays on; its picture is the page's own business
  and is not drawn under somebody else's transcript.
- **The voice goes on with the screen locked.** It used to stop the moment the page was
  hidden, on the reasoning that a voice should not talk into an empty room; a locked
  phone in a pocket is not an empty room. A whole recording that is playing goes on; a
  single line pressed stops, and leaving the page stops everything, as before.
- **An item with nothing to hear is never skipped.** The queue stops at a text without a
  recording, and the lock screen shows it as next. An article is read before it is left.
- **The lock screen** (Media Session) says the text's title, the playlist and the place
  ("Mornings · 2 of 6"), and the text's picture; its previous and next move between
  items. With the screen on, they are a press like Next and Back.
- **At a desk a playlist is Theatre with a rail:** the playlist's pictures down the side,
  the one playing marked, its end at the foot. ↓ or the wheel moves to the next item, and
  only at the end of a text, as the arrow and the swipe already did; a rail picture is a
  press like Next.
- **On a phone the recording has a foot bar:** play, the track and its clock, the speed,
  and the view as the three drawings. The bar's row at the top keeps the marks, Aa and ⋯.
- **The words at the end of a part say what they mean.** The chips under the picture
  (2026-10-08) carry their English (or the reader's own language) beside the word, from
  the gloss the page already has; nothing is asked of a model.

What it does not overturn: nothing plays on arrival from a link, the bell or the playlist
page; a swipe back plays nothing new; the end card still offers once and never refills;
no count of items played; motion stays optional, and nothing here animates.


### Refusals say what to do next — 2026-10-09

David, 2026-10-08 (calmer surfaces, board ErrorSystem). A refusal is a sentence of what
happened, in our words, and a sentence of what the reader can do now: upload a file,
paste the text, wait a stated time. "Try again later" stays only where nobody knows when
later is, and a reason the reader can do nothing with is left out. The copy lands
first; the five surfaces it is drawn on (under a field, a line in a card, a panel in
place, a connection banner, a whole page) come in a slice of their own.

- **Until a surface is built, the sentence keeps its action.** Where the board moves "Try
  again" into a button, or "the library still opens" into a panel's fact line, the words
  stay in the sentence until that button or line is drawn, so no refusal loses its way
  on in between.
- **Upload is the verb for what the reader hands us**, in refusals as on the door: "Try
  uploading it again", "Upload it again", "upload its pictures or video". Bring and Add
  are retired there.
- **Out of credits names Top up.** "You've used this month's credits. Top up, or they
  come back on 1 November." The button is drawn but stays greyed until a payment
  provider is chosen *(2026-11-15: Paddle, so until its checkout is live)*, and until
  then the date is the way on; "There is no top-up to send
  them to yet" (the parts entry, 2026-10-07) is still true of the button.
- **That refusal no longer recites the allowance and the rate.** The rate goes beside
  every balance (2026-09-23), and a refusal for credits that are spent shows no balance:
  the account page carries the number and its rate. "You've used your 480 credits for
  this month, and a credit is a minute of audio" was two clauses before it said what to
  do.
- **The front door's too-many-links refusal keeps the waitlist nudge:** "Try again in an
  hour, or join and upload them when you're in." The hour is the window the door counts.
- **The PDF sentence is now "We can't make the PDF right now. Try again in a minute."**,
  as the week's sheet entry quotes it.
- **A refusal that already carries a hint says its way on there**, not twice: the
  sign-in wall's and the private network's next steps moved into their hints, and a
  picture with no text says "Try a clearer photo or a screenshot" from both places it is
  refused.
- **What the server cannot yet say is not written.** "Try again in 1 hour" for the box's
  ceiling waits until the ceiling knows when it lifts, and the vague "we can't do this
  one right now" waits until a blocked build carries its reason.

### A playlist is a card on its tab and a page of its own — 2026-10-09

David, 2026-10-08 (calmer surfaces, boards PlaylistsTab and PlaylistDetail; targum-internal
#434). Playlists was one long page with every playlist opened out under the last. It is
now the tab's grid of cards, and each playlist has its own page at `/playlists/<id>`.

- **A card says what the playlist is at a glance:** a cover made of its first four texts'
  own pictures (a text still being made rests on its letter, and fewer than four leave
  the square empty), its name in the reading face, whose hand made it, how many texts and
  minutes, and how much of it the reader knows, in leaf, weighted by words. The one they
  are in is ringed in the primary and says "You're in it · 2 of 6".
- **The byline is the hand, said three ways.** "By you" for the reader's own; "From
  targum" for targum's sets and for anything targum's own chat made, because that chat
  is targum; "From an assistant" for anything made over the connector, without saying
  which one.
- **The one you're in** is the playlist an item was last opened from, kept on the account
  (`playlist.at`, `playlist.visited`), until it has been gone through. **Play next**, in
  a text's ⋯ on a shelf row and in a reader's ⋯, puts that text straight after the item
  the reader is on there.
- **Reordering is a drag by the grip**, with a pointer or a finger, and Alt+↑ or Alt+↓
  from any press in the row. Move up and Move down stay, for a keyboard and a screen
  reader; on a phone they leave the eye and stay for the screen reader.
- A set still waiting for its press says "Not confirmed yet" and goes to its own page to
  be pressed: the card shows the credits and never presses.

Saving for offline is the next slice's; the card and the page leave it a place.


### Every text has a picture — 2026-10-08

David, 2026-10-08, deciding the calmer home and Library: they lean on pictures, and the
laptop had drawn covers for 40 of 1,155 catalogue rows. targum-internal#429. A text's picture
comes from four places, in this order.

- **Its own.** A video's frame or poster, an article's lead image (`og:image`), a book's
  cover in its EPUB, a PDF's first page, the first of a reader's pictures. An upload's is
  captured once, when it is built, and kept beside its reader as `thumb.webp`.
- **A publisher's picture stays with the reader who added it.** An upload's own picture is
  served only from that reader's home, never off the shared shelf, and a build of a
  library text captures nothing. The library's own pictures come from a batch
  (`targum thumbs`) and only where the licence covers the picture: a video's poster under
  the video's CC BY, a StoryWeaver book's cover, a Storybooks Canada story's first page
  when the image bank's own table says CC BY. A news row's lead image is not taken, whatever
  the article's own terms: the picture is often somebody else's. NonCommercial and
  NoDerivatives pictures are not taken either. Each picture's origin and licence is written
  in `thumbs/sources.json` (not yet for the drawn covers, targum-internal#429).
- **A drawn cover, for a library row with no picture of its own.** David approved one
  estimated batch on 2026-10-08, drawn with the image model at about $0.04 a cover
  (`catalogue.cover_prompt`, the same rules as every cover). It drew 735 covers on
  2026-10-08 and 10-10. The 152 rows it missed, 151 filed after it and one it skipped,
  were drawn on 2026-10-21, also on David's approval (targum-internal#429).
- **The letter tile, until then.** For a row filed but not yet drawn, and for an upload
  with no picture of its own. The first letter on a colour by kind: teal news, iris sets
  (the scenes, the liturgy, the rabbinic shelf), clay things said (a talk, a video), muted
  for books, in card white. It costs no model, and no file is written for it. This
  departs from §4 on purpose: teal is the desk's door and clay is cost and errors, and
  here both colour a tile. One hue per tile, flat, and never on text.

What it does not overturn: readers fetch nothing (every picture is fetched at most once,
by the server, and then carried in the page or served from the box), and covers already
drawn are kept.

### Home is Your targums, and Continue leads it — 2026-10-08

David, 2026-10-08, in the same pass as the reader's bar ("everything is way too busy and
it's hard to find anything"; the calmer-surfaces boards Main, HomePhone and FirstRun).
Learn is taken apart, and **Your targums is the first page after signing in**, at `/`.
This reverses "Learn is most visits" in the nav's order, the sheet and the row of doors
(§13, 2026-09-11), "Learn on a phone is cards, not a reader" (2026-09-14) and the rail
beside the sheet (2026-09-18): there is no sheet, no rail and no row of doors any more.

- **Continue leads home.** The last few texts the reader opened or uploaded, newest first,
  four at a desk and two on a phone (a row to swipe through all of them since
  2026-10-09, "Home is Continue and one card of rows"), each a card with its picture,
  what it is, its title in its own face, how far through in leaf, and one press that
  picks up exactly where they stopped: the part, the sentence and the second (`Store.places`, targum-internal#430;
  this browser's `targum:places` for somebody signed out). A text still being built is a
  card too, and opens when it is ready. A followed series' newest instalment leads it
  once, marked New, and rings the bell, as it took the sheet before.
- **Under Continue, the shelf**, in the tabs it already had (2026-09-26); **beside it, one
  text to try next** — Learn's suggestion, the one piece of the lobby kept — **and the
  upload**, the page's one filled press. On a phone the upload comes straight after
  Continue and the suggestion after the shelf.
- **A reader with nothing yet** is told so in a line ("Nothing here yet. What you open or
  upload appears here."), with one to start with and the upload under it. The drawn
  definition of a targum leaves home: the FirstRun boards draw none, and the arrival's
  welcome already says what targum is. *(Reversed 2026-11-03, "A targum is said once":
  the welcome never said it.)*
- **The arrival is a page of its own, `/welcome`.** The same questions, one a screen, as
  the FirstRun boards draw them. Home sends a Hebrew reader who has opened nothing and
  answered nothing there; it sends anybody with nothing to ask straight back, and the
  last answer still opens the text it chose.
- **What else Learn held goes.** The greeting, the date and the count of known words
  (Your Progress counts); What to work on and Words you may already know (Your Words,
  where both already lived); the connector's banner (it is met on the way in and on
  /connect). The conversation was already only the pill at the foot (§13), and stays so.
- **The places are four: Your targums · Library · Your Progress · + Upload**, and the
  last says **Upload**, not Add (Russian «Загрузить»): the less ambiguous word, and the
  one the product uses for what a reader brought. The page it opens keeps its address.
- **No link breaks.** `/` is home; `/texts`, Your targums' address until today, and
  `/learn` send there with what they asked for (`/texts?show=uploads` is the uploads tab).
- **Every card wears its text's picture** (`TargumCovers.picture`, through
  `/thumb/<name>?drawn=1`): its own picture where it has one and the server's letter on
  the colour of its kind where it has none ("Every text has a picture", above). Home
  draws no letter of its own, except for a build, which has no folder yet.

What it does not overturn: nothing on home spends — the suggestion and every card are
links, and a build is still pressed for on the page it opens. Light only, no streaks, no
counts to beat. Talk is a pill only.

### The reader's bar goes by how often a thing is pressed — 2026-10-08

David, 2026-10-08, after nine complaints that came down to "everything is way too busy and
it's hard to find anything" (the calmer-surfaces mockups, boards ReaderBeside and
ReaderMenus). The one row of "The reader's bar is one row" (2026-10-05) stays one row and
stays calm; what changes is what stands in it, and that it is drawn rather than written.

- **In the bar, by how often it is pressed:** play (a drawing and, once the voice is
  placed, its line and clock; no longer the word "Listen"), the speed ("1×", the six
  speeds as the bar's panel, for every recorded text and not only a video), the one switch
  of marks the language has (a pointed letter אָ for vowels, а́ for Russian stress, /ə/ for
  how French is said; nothing where a language has none), the view as three line drawings
  (beside, under, the text alone), and, on a video, Beside and Theatre as two drawings.
  Then Aa and ⋯. **Icons, not words**: every one carries its name as `aria-label` and on
  the hover as `title`, through the strings catalogue, so a Russian interface hears and
  sees Russian.
- **Aa is how the text looks and what stands beside it:** text size, line spacing, the
  highlight of what you have not learned, pages or one scroll, one case at a time, then
  the level, the translation, the columns, shnayim mikra and the chanting marks.
- **⋯ keeps the rare things, in this order:** the word list, Add to playlist, talk, the
  original, the picture, then the listening rows (Hear first, the step, Hear this
  section, the recording), then full screen and Keys.
- **On a phone** the row keeps play, the marks, Aa and ⋯; the view is the first row of ⋯
  (two drawings, since one column has no "beside") and the speed is the strip's.
- While the picture is up the row under it still plays it and sets its speed, so the
  bar's play and speed stand down as Listen did.

What it overturns from 2026-10-05: Listen as a word, the vowels as a row of Aa, and the
view, the highlight, the pages and the case lens as rows of ⋯. What it keeps: one row,
paper not glass, the live choice quiet raised paper rather than a filled pill, panels as
visits, the bar stepping back, print where a portion has it, and §8's 44px for every new
press (`test_brand.py` lists the view's drawings).

### Beside, the line between the picture and the transcript moves — 2026-10-08

David, 2026-10-08 (calmer surfaces, board ReaderBeside): Theatre's picture could be made
smaller since the day before, and Beside should give the same say. "The large picture can
be made smaller" (2026-10-07) said "Beside is unchanged"; this is the change.

- **A hairline between the picture's column and the transcript**, in the rule colour,
  darkening under the pointer, with the keyboard in it, and while held. Dragged, the
  picture keeps its shape and fills the column it is given; the transcript takes the
  rest. Never narrower than a picture that shows a face (240px), never leaving the
  transcript less than a column a line can be read in (352px), and never wider than the
  window's height lets the picture be, so the line never stands off in empty paper.
- **Kept on this device** (`targum:film-split`, a share of the room, in `localStorage`),
  not on the account: a laptop and a large screen want different splits. The layout's own
  place is never written, and a double press puts it back and forgets it.
- **Every hand**, as Theatre's grip: pointer drag with capture; a vertical separator from
  the keyboard (← → a twentieth of the room, Home and End its ends) with the focus ring
  and a 44px band under a thumb. Nothing is animated.
- Beside on a wide window only. Theatre keeps its grip; a phone has one way of standing.

### The end of a part is the end of a reading, in Theatre too — 2026-10-08

David, 2026-10-08 (calmer surfaces, board ReaderTheatreEnd): Theatre gets the same end of
a section as reading. Theatre shows no transcript, so the foot that ends every text —
Done, and mark the words never marked, with its Undo — could not be reached from where a
film ends; the part ended on "Next part" alone (2026-10-07).

- **Played to its end in Theatre**, the line under the picture gives way to a block in
  the picture's column: "End of part 2 of 4" (no head on a video in one part, 2026-10-10), how many
  words here were never marked with the ones met most as quiet chips in the text's own
  face, and the text's foot. The foot is **moved in, not drawn twice**: one press, one
  Undo, one count, the same endpoints (the ledger's finish, the words marked known as
  `markRest` marks them). Next part stays under it as the one primary, and Done steps
  down to a text link beside it as it does Beside.
- **It goes back** the moment the film plays or moves, the view changes or the
  transcript opens: the foot returns under the transcript.
- **What stays:** Beside, the foot under the transcript is the end, as before; the last
  part of a recording cut in parts still opens the transcript to its foot, where the
  library's offer also is; a playlist's end is its own card. Inside a playlist an item's
  part ends under the picture too, the playlist's foot moved in (audit Q10, 2026-10-09:
  it stood at the foot of the transcript, far under a tall picture). The copy is the foot's own
  ("Done, and mark 14 words known", "Done without marking"), not new words for the same
  presses.

### An advanced reader is not asked about the commonest words — 2026-10-07

*Removed 2026-10-12 ("No word is assumed known", at the head of this section). Kept for the
record of why it was built.*

An alpha reader who reads Hebrew well, 2026-10-06: *"for me as an advanced Hebrew I know a
lot of words so it's a bit hard to mark them all"* — and *"if I mark myself as advanced
then for sure u can auto filter basic words at least and then if I don't know them I can
mark them manually"*. David's worry was the reader who says advanced and is not, because
the point of the word list is the data on what a reader knows. Both are kept.

- **The rung named on arrival draws the commonest bands plain.** On a Hebrew page, bet and
  bet plus take the easy band as known; gimel and dalet the easy and fairly easy; hey and
  vav up to moderate. Aleph and aleph plus take nothing. An assumed word is drawn as a
  known word is, and left out of the queue the arrows walk and out of "N left". It was
  also counted in "N of M known" until 2026-10-11; it no longer is, because every share
  of a text counts marks only ("Known means marked, everywhere a share is shown", above).
- **Assumed is never marked.** It is not written to the word list, not counted in the
  ledger or on the ladder, not sent to the server, and the finish press leaves it out of
  what it marks and of the number it says. The word list stays what the reader said.
- **A tap says so, and a level wins.** The card reads "assumed known" with no step
  pressed, and any step pressed on it — known included — is the reader's own mark.
- **This reads the declaration, not the seed.** "The arrival is two questions" (below)
  has the measured rung outvote the declared one. That is still true of everything it
  names: the first text, the Library's band, how hard the conversation writes. This one
  reads the answer for as long as it stands, because a page that started asking about
  "של" again after the 250th mark would read as broken. David kept it that way the same
  day, asked whether the measured rung should take over once it is in.
- **The answer changes on the You page** (David, 2026-10-07: account settings). "Your
  Hebrew", under Your languages, offers the arrival's own eight answers in its own words
  and "Not said", and a change is kept on the account and in the browser at once, so the
  next page opened draws by it. This is the one place the answer is shown back, and it is
  shown as the sentence the reader picked, never as a letter: "nothing anywhere says 'you
  said gimel'" still holds of every other page. A reader page that drew before the
  account's copy reached the browser redraws when it arrives.


### One press gets the whole video, a part at a time — 2026-10-07

David, 2026-10-07, at the end of the first part of a video he had uploaded, in Theatre:
*"there's no button to take me to the next video"* — and, of how the parts are got: *"when
the reader imports via mcp, they do give consent on the full video being imported, but
still they are asked after every part. I think for better UX the whole thing should be
done, but only start part 2 once the reader is working on part 1, and likewise part 3
when on part 2, and so on."*

A long recording is cut into parts of about twelve minutes, and each part is a page.
Until today the first was made at the press and every other waited behind a Transcribe
press on its own page, with "Uses N credits" beside it — though the press on the quote
had already taken the credits for the whole recording (the quote says the whole length,
and `Library.claim` counts the whole length against the month). So the reader was asked
again at every part for something already paid for, and the page that would have asked
could not be reached from Theatre at all: the way on was the pager at the foot of the
transcript, and Theatre does not show the transcript.

- **The press on the quote is consent to every part**, up to the credits it showed, which
  are the whole recording's and are still taken once, at that press. The quote page, the
  card in the box and the connector's quote say so: "In 4 parts, each made as you reach
  it". Nothing asks again, and a waiting part's page says it is already in the credits
  the reader confirmed rather than quoting a second price.
- **Made one ahead of the reader.** Opening a part's page asks once for the next, and the
  box makes it only if the part being opened is ready itself — a reader on a part that is
  still waiting is not working on it. So part 2 is begun when part 1 is opened, part 3
  when part 2 is, and never two ahead. Opening the same part twice makes nothing twice:
  a part already made answers that it is ready, and one on its way answers with that job.
  This replaces, for a recording only, the book's rule of asking at 60% of the way
  through a chapter; a book is unchanged.
- **A part the reader opens is made, whichever it is** (David, the same day). A waiting
  part's page has no Transcribe press any more: opening it — part 3 from the contents
  page, say — starts it, says "We're getting it ready" with the job's live status, and
  opens itself when it is made. A button stands there only to try again after a failure.
  The one-ahead rule is about making ahead of the part being opened, not about a part the
  reader opens: that one is the part they are on. The contents page has no press for a
  part either, neither a row's Transcribe nor Prepare all (David, the same day): a
  waiting part's row says it is waiting, or that it is being made with the job's live
  status, and its link opens the page that starts it.
- **Every part is still a claim.** Each is its own job row, claimed through
  `Library.press` and so `Library.claim` at the money the part will cost, settled to what
  it spent, and released if it fails. It takes no credits — those were taken at the
  press — so the total a reader is charged is the total they were shown. If a rail
  refuses (the day's rate, the box's ceiling), nothing is made and the door says the
  refusal in its own words. There is no top-up to send them to yet; the refusal says
  when it lifts.
- **The model cannot make a part.** The ask is the reader's own page, on the reader's
  own visit, through the session that page was opened in; no tool the connector or the
  chat holds reaches it. "A chat turn never spends without a quoted, consented job"
  (CLAUDE.md) holds: the quoted, consented job is the recording, and a part is a piece
  of it.
- **The door at the end of a part.** "Next part", §13's pill, under the picture in Theatre
  and in Beside once the voice reaches the last line or the film ends — so it is there
  for a reader who stepped to the last line as well as one who watched to the end — and
  the pager keeps its place at the foot of the transcript. Ready, it opens the part.
  Being made, it says "We're getting it ready", and pressed then it says it will open
  the part when it is ready and does, because the press was the reader's. Failed, it
  says why and offers Try again, the same ask under the same consent. Nothing plays by
  itself: the next part opens waiting for its press, like any text, and there is no
  auto-advance (a swipe is a press only inside a playlist, 2026-09-23). In Beside, where
  the foot of the transcript is on screen beside it, "Next part" is the one teal pill and
  Done steps down to a text link (David, the same day; "The foot is one block" asked for
  one primary colour); Theatre shows no foot and is unchanged. On the last
  part there is no door; in Theatre the transcript opens to its foot when the film
  ends, where Done and the library's next offer are, as a playlist's end opens it to
  its card. In a playlist the row's own Next stands instead. Since 2026-10-11 the row
  under the picture also says which part it is, with Previous part and Next part either
  side, from the first second of a part ("The row under the picture goes to the next
  part"); its Next part is this door's press, and pressed while the part is being made it
  brings the door up to say so.

What it does not reopen: a book is still bought a chapter at a time behind its 60%
prefetch and its Translate press; a playlist's set is still claimed all or nothing; and a
quote is still information that only the reader's press turns into spending.


### The large picture can be made smaller — 2026-10-07

David, 2026-10-07, watching in Theatre: *"while in theater mode I want the ability to drag
on the video and make it smaller or bigger, giving more room to text"* — and, of the
default, *"I like the theater default though! It looks great."* So the picture keeps the
size "A video stands beside its transcript, or large" (2026-10-05) gives it, and a reader
may take it down from there.

- **A grip on the picture's lower edge.** The edge, not a corner: the picture stands in
  the middle and keeps its shape, so the one thing a reader trades is height, and the
  line under it takes what the picture gives up. A corner would promise a free shape it
  cannot have. Dragged, the picture scales and is never cropped, from its full size down
  to three tenths of it (never under 280px wide); it never grows past the default.
- **Quiet until wanted.** The grip is a short pale bar inside the picture's foot, shown
  only while the pointer is over the picture or the grip has the keyboard, and faint on a
  touch screen, which has no hover. It takes no room: a reader who never touches it sees
  Theatre exactly as before, to the pixel, and a test pins that. It steps back with the
  row while the film plays (C).
- **Every hand.** Pointer drag with capture (mouse, touch, pen); from the keyboard it is a
  separator — ↑ ↓ step a tenth, Home the smallest, End the full size — with the focus ring
  in the focus colour and a 44px band to take hold of. A double press puts it back to the
  default. No snap is animated, with or without `prefers-reduced-motion`.
- **Kept per reader, like the view** (`targum:film-size`, a share of the full size), and
  only in Theatre on a wide window. Beside is unchanged; a phone has no Theatre and no
  grip. At the full size nothing is stored.

What it does not reopen: "The picture can be picked up" (2026-09-13) stays retired. The
picture does not move, has no corner and is sized only downward from where the layout
puts it.


### A text you leave puts the desk in its language — 2026-10-07

David, 2026-10-07: *"if I imported a text in russian from the mcp, then read it, when I
click out (i.e. by clicking logo in top left) I should arrive in that language's
interface — not in Hebrew. This should work for any language that way."* The mark in the
reader's corner went to `/` and carried nothing, so Learn opened in whatever the menu last
said, which for almost everybody is Hebrew, because almost nobody opens the menu.

**Leaving a text is a press of the language menu.** The mark, and "Continue in chat",
carry the text's language as `?learning=ru`, and the desk page they land on takes it the
way it takes a press: kept in this browser and on the account, so the next page and the
other device open in it too. The page then drops it from its own address, so a reload or
a bookmark is the plain page and not a second press. Not `?lang=`, which is the language
the *page* speaks on every public page (§12, 2026-09-22): the front door would have
answered a signed-out visitor leaving a Russian text in Russian chrome, which is a
different question.

- **A language the account has not ticked is turned on.** A text in Russian that came in
  over the connector is on the shelf of an account that still says Hebrew alone. Opening
  it and leaving it from its corner says what you are learning more plainly than a tick
  on /you, for the reason asking to practise French did (2026-09-23), and like that it
  only ever adds. Shown once and not kept, the desk would argue with itself a page later:
  Learn in Russian, the Library back in Hebrew, and the phone in Hebrew. It writes one
  row, spends nothing, and one untick on /you takes it back. `REQUIRED_LEARNING` still
  keeps Hebrew on.
- **A language targum has no desk for changes nothing.** A text in English, Spanish or
  anything outside `READING` lands on Learn in the language it was already in. The
  server refuses it as well; the page is not the boundary.
- **Signed out, the browser keeps it,** as it keeps a menu press. The front door ignores
  the word, and a signed-out visitor's page is unchanged.
- **Readers built before this go home as they did** until they are written again. Their
  script is inside the file, and every page answers with `Referrer-Policy: no-referrer`,
  so Learn cannot see where it was arrived from. No rebuild is needed for it: every
  deploy's `targum rebuild` writes every reader page again from what is cached, so the
  next deploy carries the word into all of them.

### Today's news is the connector's first stop — 2026-10-07

On 2026-10-07 David asked ChatGPT, with targum switched on, for an article in Russian from
today's news, then for something on culture. The box's tool log shows ChatGPT never asked
targum: it used its own web search, came back with two Israel-related pieces from outlets
targum does not follow, and called targum only to look at each and get it ready. targum
followed nine Russian publishers by then; nothing sent a host to them.

- **The connector says every language it teaches.** `mcp_http.INSTRUCTIONS` and the chat's
  own prompt opened "a reading app for people learning Hebrew", which reads to a host as
  "Israel". Both now say "a reading app for people learning languages" and name none, so
  neither falls behind a language targum adds; the chat no longer says "Hebrew comes
  first": the ledger names the language each conversation is in (David).
- **targum's own sources are asked first.** One sentence in the instructions: when the
  reader asks for something to read, news included, call `search_sources` or `find_text`
  first, and use the host's own web search only when they find nothing that fits. A host
  may still ignore it; the eval's `news` conversation checks that a host which follows
  the instructions asks targum first.
- **`search_sources` is titled "Today's news to read".** It was "What publishers put out",
  which named what the tool is made of rather than what a reader asks for, and a host
  matches a request to a title.
- **News can be asked for by topic.** Eight topics (world, politics, economy, culture,
  science, tech, sport, health), read from the section a feed names for each article, from
  a publisher row whose feed is one section, or from a section word in the article's
  address, and never guessed. An article with none is still found by a search without a
  topic.

### The connector finds with one tool — 2026-10-06

Over the connector, Claude and ChatGPT were handed three tools for finding something
to read: `search_library`, `search_my_shelf` and `suggest_next`. A host had to choose
between them before it knew what the reader meant, and it often chose wrong first:
the library searched for a text already on the shelf, the shelf searched for one still
in the library. All three descriptions were also read on every turn. David replaced them
with one tool on 2026-10-06, `find_text`, titled "Find something to read".

- **One question, one tool.** With words to look for, it returns the reader's own texts
  first, then the library's, and a library text already on the shelf appears once, as
  the shelf's row. With no words, it returns what `suggest_next` returns, ranked for the
  reader, or the reader's own texts newest opened first when it is asked for theirs.
  Each row says where it came from, `mine` or `library`.
- **Hosts see 15 tools, not 17.** Fewer tools means fewer wrong first calls and a shorter
  list read every turn. `find_text` reuses the three functions and copies none of their
  logic, so a row reads exactly as it did.
- **The scope still decides.** A connection that was not granted the record sees no
  text of the reader's. There `find_text` searches the library alone and ranks it the
  library's way, gentlest first.
- **targum's own chat keeps all three.** Its page draws each result by the tool's name,
  and its prompt names them, so it is not offered `find_text`.
- **The old names still answer.** A conversation that listed the tools before the change
  can still call the three by name, under the same scopes. They are no longer listed.
- **A name searched for is not held to the reader's ceiling.** When the reader names a
  text, they want that text, even if it is harder than what they would be offered.

### A card in someone else's chat — 2026-10-06

Over the connector, everything targum says arrives as text the host's model reads and
then rewrites. A build in progress is a model calling `check_job` again and again and
saying "still working". A text is a long link the model has to copy out character by
character. Claude and ChatGPT can now each draw a small page of a server's own inside
the conversation (the MCP Apps extension, which ChatGPT's Apps SDK speaks too): the server
names a `ui://` resource on a tool, the host draws it in a sandboxed frame, and the frame
talks to the host and to nobody else. David asked for build progress to be shown this way
on 2026-10-06.

- **Two cards, and a third needs an entry here first.** *A text*: its title in the
  reading face, Hebrew `dir="rtl"`, how long it is, how much of it the reader knows, and
  one door that opens it on targum. *A build*: what stage it is at, how many chapters are
  ready of how many, the time left where it can honestly be estimated, and the door once
  the text is ready.
- **A card is chrome, not a reader.** It is drawn as the desk is (§13): the chrome's sans,
  named and never fetched; ink and teal; the radii and the type scale `test_brand.py`
  already holds. No emoji, no exclamation marks, no streaks, no confetti when a build
  finishes. Motion only under `prefers-reduced-motion: no-preference`.
- **It fetches nothing.** The page, its style and its script are inline in the resource
  the server hands over. No font, image, stylesheet or script from the network, ours
  included, which is the readers' rule applied to a frame we do not own, as it was to mail
  (2026-09-27). Whatever the card shows comes in from the tool result. A build card stays
  current by asking the host to call `check_job` again, which is free and read only.
- **A card never presses.** It can open a page of ours and it can ask for a read-only
  tool. It cannot start a build, confirm a quote or call `record_turn`: the press stays on
  targum's own page, and the scope stays the one press that lasts ("A scope is a press that
  lasts"). A card that could spend would be the model's hand with a button drawn on it.
- **The model is told less, not more.** The model gets one line it can say; the card
  gets the rows. A text card means the model writes no link, which is faster and cannot
  garble one.
- **Text is still the floor.** A host that draws no cards, or a reader who switched them
  off, gets exactly what the tool returns today: the same line and the same link.

**Two exceptions, both David's, 2026-10-06:**

- **A card takes the host's theme.** "There is one look, and it is light" (2026-09-19)
  holds everywhere targum draws its own page. A card is drawn inside somebody else's,
  and a light card in a dark ChatGPT is a bright rectangle in a dark room. So a card
  follows the theme the host hands it, light or dark, in a dark reading of the same
  palette that `test_brand.py` holds. Nowhere else changes.
- **A text card can play audio the text already has.** Hearing a line without leaving
  the chat is the most delightful thing a card can do. The play button is there only
  where a recording already exists (a scene, Be'eri, PocketTorah, a voice the reader
  already paid for), it streams from targum.page, and it never spends: a text with no
  voice has no button, and giving it one is still a press on targum's own page. This is
  the one fetch a card makes, and it is audio from our own origin, never a script,
  style, font or image.

**The dark reading** (built with the build card, 2026-10-06). It invents no colour: each
light token is swapped for the value §4 already gives it on ink, and nothing else on the
card changes. `card.css` holds both columns and `test_brand.py` pins them value by value.

| token | light | dark |
|---|---|---|
| card | `#fffdf9` | `#201e1b` |
| ink | `#1c1a17` | `#e6e1d8` |
| muted | `#6b645c` | `#9a9288` |
| edge | ink at 8% | `#322e29` |
| teal, the door | `#1f6f6b` | `#6fb8b3` |
| text on teal | `#fffdf9` | `#0f1a19` |
| leaf, the bar | `#5a7340` | `#a8c37e` |
| track | `#ece7de` | `#322e29` |

The frame's own ground is transparent in both, so the host's page shows round the card.
The build card follows a build by asking for `check_job` with `wait_seconds` until it is
done or has stopped, and gives up after an hour or three failed asks, saying so. Where a
host draws several cards for one build, the newest follows and the others show what it
hears.

**The text card** (built 2026-10-06) is drawn beside `find_text` and `open_library_text`,
one card a text and a short stack of them for a list, as many as the tool returned. Each
says its title in the reading face, the English title where there is one, its length in
minutes (a shelf text's words at the library's 130 a minute), how much of it the reader
knows in the app's own sentence ("You know about 7 words in 10 here", from the same
catalogue keys; *superseded 2026-10-29: an exact percentage, "You know 72% of the words
here"*), and one door: Open, to the short link, or Open in the library for a
library text not yet on the shelf, which goes to our library page where it is got ready.
Beside `search_sources` it draws each article a publisher put out, a text not yet on
targum, with who published it, and its door (Read on targum, or Watch or Listen for a
video or an episode) opens our add page with the article's address already in the box,
where the reader looks and presses: never the publisher's page, and never with Listen
(2026-10-06). It asks for no tool at all. Both cards speak to their host through one shared bridge.

Its play button is Listen, in outline beside the filled door, and is there only when the
text already has a recording on the disk: the manifest beside an import or a voice the
reader paid for on Hear, a scene's own voicing, or the recording attached to the text's
source (Be'eri, PocketTorah, LibriVox), credited as "Read by" where the licence names a
reader. **The card cannot use the reader's session.** It plays from a host's frame on
another origin, and the cookie is `SameSite=Lax` and third-party there. So the tool
result carries, beside the rows and never in what the model reads, an address of the
form `/heard?t=<token>`. The token is a random key the server keeps against that one file
for twenty minutes, in memory. It names no path, opens nothing else, and is forgotten on a
restart. Past its time the button goes. The card's frame names targum.page in
`resourceDomains`, the extension's field that reaches `media-src`, and nothing else.
While a token lives, anyone holding the address can play that one recording without
signing in. That is the price of a card that plays, and twenty minutes is how it is kept
small.

### The connector is handed a sample of the known words — 2026-10-06

`how_to_talk` handed a host the reader's whole known list, 1,483 words on David's
ledger, beside 774 common words it overlapped with: about 22,000 characters the host
read before its first line and carried on every turn after. Over the connector it now
hands the commonest 300 known words by frequency, leaving out laughter and stretched
spellings and anything already in the common list, and says so ("the commonest 300 of
the 1,483 they have marked known"). The count is still the reader's real total.

targum's own chat keeps the whole list. It holds the prompt itself and can cache it, so
the size costs it far less. "One contract, both surfaces" (2026-09-23) still holds for
the rules. The two surfaces differ only in how many of the reader's words they are
shown (David, 2026-10-06).

### A verse taller than the page is cut between its lines — 2026-10-05

Rashi stays on by default and at full length (David, after the QA pass before the
portion's post). A verse with Rashi beside it runs to thirty lines on a phone, and a page
was a run of whole verses, so that verse had a page of its own that ran on under the
arrows, the page count, the words tab and the player.

- **A page never has a line under what stands at the foot.** A verse taller than the
  room is cut across pages between two of its lines, never through one: the verse and its
  translation are on the first piece, and the commentary carries on over the next. The
  foot of the text takes a page of its own when the last page has no room for it. On
  paper nothing is cut.
- **The voice follows the verse, not the block.** While a recording plays, the reader is
  turned to the page the verse being said is on, and its Hebrew line is brought to the
  top third of the room. The commentary under it is the reader's to page through.
- **A press that waits says so.** Download PDF is set on the box and takes seconds; the
  press reads "Preparing PDF…" in muted ink until the file is in hand. No spinner.

### A video stands beside its transcript, or large — 2026-10-05

A video text was a picture in a corner of the reading page — picked up, moved and sized
by hand — with the strip floating under it as its transport and a black full-screen mode
of its own. David chose three changes from mockups on the Kan driving-licence clip
(targum-internal#422, part of #409), building on the one-row bar above:

- **A · Beside.** The picture at the left, no chrome on it. One thin row under it: play
  and pause, the time, a hairline of where the voice is with a faint leaf band for the
  line being said, the length, the speed ("1× ▾", the six speeds as one of the bar's
  panels, under its press) and Loop this line. Under that what it is and whose: the
  title, the English title, the credit, the licence, the part and "Watch on YouTube". The
  transcript beside it follows the voice, the line being said lit with the band a chanted
  verse has, English under each line, words tappable with the reader's levels; the word
  being said is §8's selection chip where the recording was aligned word by word. The
  picture holds the left whichever way the text reads, as in the mockups — a Hebrew
  transcript's lines then begin at the window's right edge — so this one layout names the
  side per direction rather than by the reading direction.
- **B · Theatre.** The picture large, and under its row the line being said set large:
  it is the transcript's own line, copied in as the clock reaches it, so its words are
  tappable, carry their levels and light as they are said; the English small under it,
  the lines either side faded. It is a line of the transcript, not a caption over a
  film, so between two sentences it holds the one just said (the full-screen subtitle
  went dark between lines; that mode is gone). A long line is set smaller rather than run
  off the window. Transcript opens the transcript under the picture, centred at the
  reading measure, and the picture stays at the top as it scrolls (2026-10-11; it was a
  panel at the right); with it open the line being said is the transcript's alone, lit
  there, and is not set again under the picture (audit Q10, 2026-10-09: an upright video
  read every line twice).
- **The switch.** "Beside | Theatre" in the bar, kept per reader (`targum:film-view`),
  like the speed, and `v` turns between them. Listen is not in the bar while the picture
  is up: the row under it plays it.
- **C · It steps back.** While it plays the bar and the row fade, and what is left is
  the picture, the hairline (the picture's width now) and the line being said. A pause,
  the pointer, a touch or a key brings them back; nothing steps back while a panel or a
  word's card is out, or while the keyboard is in the row. A word tapped while it plays
  stops it, so its card opens over the paused frame, which steps down under it, and the
  word stays marked in the line. `prefers-reduced-motion` keeps the change, not the fade.
- **On a phone**, one way of standing: the picture the window's width (an upright one
  held to under half the window, in the middle), its row, and the transcript under them,
  the picture staying at the top under the bar as the transcript scrolls. No switch.
- **Keys.** Space plays and pauses as on every text; ↑ ↓ the line before and after, and
  in Theatre with the transcript put away ← → as well; Escape shuts a panel or a card and
  brings the row back. The speed panel takes focus from the keyboard and gives it back.

What stays: the picture is put away and brought back from ⋯, still kept per text
(`targum:video-shut:`), and put away the page is the audio reader — Listen, the strip
once pressed, and the strip's toggle to bring the picture back. ⋯ carries Hear first, the
step either side and the file while the picture is up, because the strip that carried
them is not on the page. Full screen is the browser's, under ⋯, as on every text. The
picture comes from the reader's own folder and nothing is fetched. Inside a playlist a
video opens in Theatre, writing nothing; its end opens the transcript, where the end is.

What it overturns: "The picture can be picked up" (2026-09-13), "The picture's keys say
what they do" (2026-09-14) and the docked half of "A video text opens as its transcript"
(2026-09-17) — there is no corner, grip, size key or full-screen frame any more, and the
stores of the corner, the place, the size and full screen are no longer read. The
picture also left the phone's band: it stands at the top and is never put away by a
word's card. The 44px list in `test_brand.py` names the new presses.

### The reader's bar is one row — 2026-10-05

The bar had grown to about fifteen controls on two rows of dark filled pills, and the text
began a third of the way down the window. David chose three changes from mockups on the
real Bereshit reader (targum-internal#421, part of #409), for **every text**, not only
portions:

- **A · One row.** The mark, the title, "N of M known", then at the far end **Listen**
  (with the recording choice inside it, "Chanted ▾", where an aliyah carries two),
  **Aa**, **print** and **⋯**. Text labels and thin icons, nothing filled: the live choice
  is underlined in leaf (§4, "progress, known") and a toggle is a small switch, leaf when
  on. The same row on a phone, smaller; the English title waits for a wide window and the
  count for anything wider than a phone.
- **Aa** is how the text is set and what stands beside it: the level, the translation,
  the columns beside the verse, shnayim mikra, the vowels or stress marks, the te'amim,
  "As said", text size (a small A, a line for where the size stands, a large A) and line
  spacing. Plain labelled rows; only the rows the text has.
- **Read is the only layout; shnayim mikra is a practice** (David, on the live site, the
  same day). The first build offered "Layout: Read / By verse / By aliyah", and in the
  last two the column switches stayed pressed and did nothing, with nothing saying why.
  So the practice is its own switch in Aa, where Onkelos is beside the text as before.
  On, it says what it is — "Each verse twice in Hebrew, then once in Onkelos" — and
  offers By verse and By aliyah (By chapter on a book). While it is on, the column
  switches are grey, with "Shown in Read" under their heading, and the ×/+ on the columns
  are not drawn; pressing a column's switch puts the practice down and brings the text
  back to Read with that column on.
- **Print** is a two-line choice, this aliyah or the whole portion and its haftarah, and
  is drawn only where a server can set the paper (a portion's reader; "The week's sheet
  is a download", below). Any other text's edition is still the command line's.
- **⋯** keeps the rare things, each a row named by itself: the view (beside, under, the
  text alone — the drawings, without the sliding pill), pages or one scroll, highlighting,
  the word list, the case lens, the picture and the original, full screen, talk, Keys (the
  row says the word, the press keeps the mark), Add to playlist and Hear this section.
- **B · The columns switch themselves.** Under the pointer a column's name carries a
  quiet ×; a column turned off leaves a faint "+ Rashi · English" at the head of the first
  verse while another column stands. Both press Aa's own switch, so there is one idea of
  what is on. A phone has no hover and draws no ×: Aa is the way in there.
- **C · The bar steps back.** While a reader scrolls on or listens it fades to the mark,
  the count and pause with a thin line of where the voice is; it comes back for the
  pointer near the top, a scroll up, a pause, Escape, or keyboard focus in it, and never
  steps back while one of its panels is out. Its ground is **paper, not glass** — solid,
  so no text shows through — and its height never changes, so nothing on the page moves.
  The fade is 400ms and honours `prefers-reduced-motion`.
- **Panels are visits.** Each opens under its press on a wide window and as a sheet from
  the foot on a phone, over the page and laying nothing out (the 2026-09-14 rule for ⋯,
  below). One at a time; `aria-expanded` on the press; focus goes in when opened from the
  keyboard and back to the press on Escape; a press outside shuts it.

- **The strip waits for Listen** (David, reviewing the first build of this, same day). It
  stood at the foot the moment a recorded text opened (2026-09-03, below), which with ▶
  Listen in the bar said "you can hear this" twice. Now nothing stands at the foot when a
  text opens. Pressing Listen — or Space, or a line's own press — starts the voice and
  brings up a slim strip in the bar's style: paper, a hairline, a pill, the play press in
  ink. It carries the line of where the voice is, the step back and on, the speed, Hear
  first where it applies, the picture where there is one, the file, and ×. Its × puts it
  away and hands focus back to Listen; nothing is remembered, so the next text opens the
  same way. On a phone the file and the credit are in ⋯, as they were. A text with video
  kept its strip standing for a day, as the picture's transport; since the video viewer
  below (#422) the row under the picture is its transport, and the strip is what a video
  text has once its picture is put away — waiting for Listen like any other.

What it does not overturn: the strip is still the transport, with every control it had;
the keyboard's letters are unchanged; §8's 44px reach holds for every new press, and
`test_brand.py` lists them.

### Olim have a door of their own, and the front door is what it was — 2026-09-29

The ICP set on 2026-09-29 names the first reader: an educated oleh, English- or
Russian-speaking, whose ulpan ended and whose Hebrew stopped where it did
(targum-internal#384). The front door speaks to every learner at once, modern and
biblical, at any level, and an oleh reading it has to work out whether it is for them.
"I think we should not change the landing page," David wrote, "but we can have a new
landing page just for olim."

So `/aliyah` stands beside the front door, and the front door does not change and does
not point at it. It is the address a post in an olim group carries.

- **It is drawn from the front door's parts**: the bar, the waitlist's form, the foot and
  `landing.css`, which gains three small rules for it and no new value. The bar's places
  are the front door's own, so they lead there.
- **The headline is what they would pay for**, their own Hebrew: "Learn Hebrew from your
  own life in Israel." It takes the landing display step, as the one headline of a public
  landing page (2026-08-31, below).
- **It answers the four moments that send an oleh looking**: ulpan ended, the letter that
  cannot be read, living beside the language, and apps made for children. One tile each.
- **The Hebrew it shows is four lines an oleh is sent**, from the bank, the school, the
  building and the clinic, pointed, with the page's language under each.
- **It leaves the Torah to the front door.** No section on it and no "one list, from
  Genesis to the news": the GTM note had already said that line reads as a bible tool to
  an oleh.
- **It carries no script.** Nothing on it moves, so it is the one public page that is
  only a page.
- **English and Russian**, addressed as every public page is. One sentence is adapted and
  not translated: the English reader gets by in English and the Russian reader in
  Russian.
- **It is there while the front door is** and 404 while it is not, because its one ask is
  the waitlist. Somebody with an account is not asked to join (§6).

Every claim on it is one the product keeps today: a photo of a page and a screenshot of a
chat both become a text.

**Redrawn on the rebuilt front door, 2026-10-02.** The new front door (#555) took out
most of the parts this page was drawn from, and David chose to redraw it on the new ones
rather than keep the old sheet: the hero with the waitlist where the front door has its
box, and the four lines beside it where the word card stands; "After ulpan" as the How
cards, two by two; the band of tiles on ink; the questions; and the front door's ending.
The band and the ending are partials both pages include. The ulpan ladder's part went,
as it did on the front door. It still carries no script, so the band's waveforms are
written into the markup rather than drawn by one.

### The focus ring on the public pages is teal — 2026-10-02

A design review measured the gold ring at 2.31:1 on the desk's ground and 2.80:1 on its
cards; WCAG 1.4.11 asks 3:1 of a focus indicator. The public pages stand on that ground
everywhere. There the ring draws in teal, 4.8:1, the colour a focused field already
rings in (§13), so those pages now have one focus colour rather than two. `--focus`
itself was left gold for the reader, on paper; since 2026-10-11 it is teal everywhere
("The focus ring is teal everywhere").

### The front door keeps its look and moves its promise up — 2026-10-02

A tester called the front page "kinda directionless … what are the killer features
exactly? Found my answer near the bottom", and the answer he found was section 8 of 10:
*If it's in Hebrew, you can learn from it here.* A rebuild around that one promise was
tried on 2026-10-01 and set aside the same day: it lost what the page already did well —
a hero that says what targum is, and the reader under it proving it. So the page stays,
and is sharpened (targum-internal#399):

- **The hero is today's headline and lede, with one call to action**: the box, and under
  it the live page's own four points (start at any level, upload any text or media,
  hundreds of free texts and videos, no credit card required); written anew they read
  as generated (David, 2026-10-02). The lede was rewritten on 2026-10-21 (targum-internal#477) without its
  aphorism opener and its colon list, its two AI tells; the headline and
  the four points stand as they were.
  The whole word card stands beside the headline; the reader runs the full width under
  both and, leaving the top, makes room for the card in one 400ms move, keeping its
  height so nothing under it rises, and the card stays beside it while the lines are read.
- **The demos move once you reach them, and only then** (§8's "rare and purposeful" is
  kept by being the demonstration rather than decoration): the film plays itself when it
  is mostly in view below the top, each word lit as it is said and the card turning to
  one word a line; the chat's turns arrive one after another the first time the phone is
  seen, the correction's double line drawn a beat later; the vowels settle onto the
  letters one by one in reading order. The first press or key inside the reader hands the
  film to the reader for good. With reduced motion none of it moves, and without the
  script it is all simply there.
- **"Your own Hebrew" is the first part after the reader**, where it was the eighth. The
  live box stays under the headline (targum-internal#399, the entry below); this part
  shows what it gives back once you're in, drawn (the sentence about the link, how much
  you already know, when it's ready), and under it the places it reads, on ink: a photo
  of a page (a letter, a form, a sign) among them.
- **Seven stops, each answering one question**: what is it, show me, does it work on my
  Hebrew, how does it help me learn, can I practise, what is already here, how do I get
  in; the questions come before the waitlist, so the page ends on it. "Watch and listen",
  "Every word", the vowels, "Your progress" and the Torah's own part were folded into
  those or cut, because each said again what another said, and the closing form asked
  again straight under the waitlist. About a quarter shorter.
- **What is underneath is said where it is used**, in plain words and without numbers,
  model names or where texts come from: words reduced to dictionary form, root and
  binyan from scholars' analysis for the Bible and a language model elsewhere; vowels
  added and every guess marked; one word list for biblical and modern Hebrew; recordings
  timed to the voice; the portion chanted, each word lit as it is sung.
- **"Talk to targum" shows its chat on a phone, drawn as /chat draws it** (§9): turns at
  opposite edges in one ink, the correction in small capitals, why folded under a
  hairline, no bubbles. Claude and ChatGPT are one line beside it.
  *(Amended 2026-11-15, David: for the reader's lines, superseded by "Talk is a sheet
  over a dimmed page", 2026-10-09 — the reader's lines are in the teal wash at the end
  edge, targum's on the card.)*
- **Every colour the page draws is a named token** in its `:root`, and `test_landing.py`
  keeps literals out of the rules; spacing takes eight steps (`--space-1` to `--space-8`);
  the page breaks at 30, 40 and 56rem only.
- **No claim about the order people are let in** (the batch takes the oldest, but David
  also lets people in by hand, 2026-09-28), and no promise that the waitlist hears the
  price first, which is not decided.

### The week's sheet is the edition, twice — 2026-09-28

`targum export mikra` prints the week's shnayim mikra sheet (targum-internal#105): the
portion with Onkelos beside each verse, the haftarah with the reader's language beside it,
and with `--for` the words the reader looked up that week. Everything under "A text can
be printed" below holds; this says only what the sheet adds.

- **Two readings, one page.** The portion leads under the page's title; the haftarah
  follows under a title of its own, on the same run of paper rather than a fresh sheet,
  for the reason chapters run on. The portion is set beside Onkelos because that is the
  practice — twice the text, once the targum — and the haftarah beside the reader's
  language because it is read once and never with a targum (targum-internal#203). Where
  the shelf has no Onkelos, the reader's language stands beside the portion and the
  command says so; paper does not.
- **One list, at the end, and it is the reader's.** No list after an aliyah: a portion's
  hard words would be pages of them. The one list is the words looked up that week, once
  each, leaving out any since marked known or ignored — read off the record of use, whose
  look-ups name their word since this day (David, 2026-09-28). Where the record names none
  — off on the box, stopped by the reader, or a week before it did — the list is the words
  kept that week instead, and **its heading says which**: "Words you looked up this week"
  or "Words you kept this week". Each word carries the reader's own note, or the meaning
  the page gave when it was kept, or the week's texts' first sense, and is left off where
  there is none, as the edition leaves one off.
- **The week is the portion page's week**: it begins when `pointing_at` turns, motzei
  Shabbat on the one clock, so the sheet and the page agree on which week a word belongs to.
- **A look-up names its word, and nothing else does.** The dictionary form, under the
  language of the row it was met in, so an Onkelos word is Aramaic. The privacy notice
  (clause 3.6) and the account page's plain account both say so, and the record is still
  behind `TARGUM_EVENTS` and the reader's own switch.

### A link tried on the front page is built when they are let in, on targum — 2026-10-01

The front page's box (targum-internal#399) lets a stranger paste a link and see what it is.
Joining keeps the link with their place. David chose on 2026-10-01 that **letting them in
builds it, and targum pays**: "let-in builds the saved link". It is waiting for them the
first time they sign in, and the box's copy says so ("When your turn comes, it'll be
waiting for you, ready to learn from.").

This is the one build nobody presses for, so what keeps it inside the rules is written
down. The operator's press, Let in or Open the door, is the consent, and only for a link
the person chose and joined with. The build still goes through `Library.press` and so
`Library.claim`, is a `job` row like any other, and is owned by the new account. It is a
`gift`: it passes the account's money and hours rails and records no hours against their
eight, because targum is paying, and it is held to the box ceiling like everything else.
`gift` is a field on the job, never read from a request. A describe or a build that
fails leaves the link saved, and the invitation has already gone by then. `targum
open-the-door` on the command line has no worker to build with, so it says which saved
links it left unbuilt.

### A word said from its card is on targum — 2026-10-07

Every word card offers Hear (targum#618, after a tester asked for "a way to play the word
so I can hear what it sounds like"). Where the page's recording covers the word it plays
that. Everywhere else the press makes a clip with the voice, and David chose on 2026-10-07
that **targum pays for it**: a word is about a second of speech, a fraction of a cent, and
a reader should not weigh a cost before hearing one.

So it is a `gift` on the same rails as the let-in build above. The press is the reader's
own, it goes through `Library.claim_turn`, it is a `job` row of kind `chat`, and it is
settled to the clip's measured seconds. As a gift it passes the account's money and hours
rails and records no hours against their eight, and it is held to the box ceiling. The
clip is kept by what was said, so the same word in the same language is made once and is
free for everyone after. One word, or the few a fixed expression is: a sentence is the
chat's to say, and is charged there.

### /about says what was built, day by day — 2026-09-29

"I want /about to show that we're building in public, and display day by day what's been
built or improved, without getting too technical, without saying what doesn't need to be
said out loud," David wrote, and chose the rest. The heading is **targum is built in
public**. The calendar stays, and under it each day has one to three lines, newest first,
from the first day. The page draws the newest ninety.

- **It is written for peers and partners**, and it is plain outcomes: what changed for
  somebody using targum, and nothing about how. This is §6's "the specific line", without
  the selling; the page asks for nothing.
- **Two subjects are not said: the back office, and where a text comes from.** Work that
  is built and not switched on is said like anything else.
- **Nobody reads a day's lines before they are shown**, as nobody reads the weekly. The
  guard is `about.refused()`, asked by a test and again by the page, so a refused line
  that reached the file is still not drawn. A word comes off its list when David takes
  it off.
- **The lines are English on every page.** The Russian page says its own heading and
  dates, and marks the list `lang="en"`.
- The list is ink and ink-soft on the card, with a rule between days. Leaf stays the
  calendar's (§4), and the date stands over its lines on a phone.

`deploy/built.md` is the brief.

### The copy audit's answers — 2026-09-28

The English copy was audited end to end (`COPY_AUDIT.md`). Its open questions went to
David, and he answered them (`COPY_QUESTIONS.md`). Five of the answers undo names or
silences recorded in earlier entries below. They are listed here so nobody restores the
old wording.

- **"Save as a text", not "Save as targum"** (2026-09-06). A newcomer doesn't know that
  "a targum" is our word for a bilingual text, and without the article the label read
  like a file-dialog item.
- **The sign-in page is headed "Sign in to targum"** (2026-08-24 cut its copy). The
  tagline headed a page people reach by pressing Sign in, and the only "Sign in" on it
  was a link back to itself. The sign-in email already used this heading.
- **The ladders say what they are** (2026-08-24: "the limit is all that is said"). A
  newcomer meets "ב+" or "A2" with nothing to say which end is the start. Hebrew: "Ulpan
  classes in Israel run from aleph, for beginners, to vav." Other languages: "The
  European scale runs from A1, for beginners, to C2." The limit, "A guide, not a
  placement", still follows each. *(Superseded on Your Progress on 2026-10-29, "Your
  level, v3": no ulpan explainer there.)*
- **No "free" inside the product.** This applies §6 ("inside the product there is no
  price") to two places that had drifted: the refusals that ended "The library is always
  free" now say "The library still opens", and the From targum playlists (#415) now say
  "Opening them uses no credits".
- **Followed series are "Following", not "Your subscriptions"**, so the word stays free
  for a paid plan. /you is "Your profile" everywhere. *(Superseded 2026-10-09: /you is "Your account".)*

What does **not** change: the approval page still says "Chatting is included" and names
no allowance (2026-09-24). Only the public /connect FAQ says what chatting is included
in: "your monthly credits". That is true, since a turn is metered into the monthly pool
(2026-09-23), which is also why "Chatting uses no credits" was rejected.


### The copy audit's answers, where they were behaviour — 2026-09-28

The entry above is the wording. These are the answers that needed code (`COPY_QUESTIONS.md`
§B, §C and §E), each because a page said something the code did not do.

- **A signed-in reader is not asked to join.** This amends "The weekly, the parasha and
  the dailies are drawn as the front door is" (2026-09-27, below), which ends each page on
  the waitlist. §6 says somebody who has chosen targum is not sold to again, so for a
  reader with a session the bar's Join the waitlist, the hero's form and the closing
  section are not drawn, and the Read button leads the hero, ink-filled. A stranger sees
  the page as it was.
- **A spending press has its cost beside it.** The press page, the set page and Telegram
  already said "Uses N credits"; now the Add page's card, the chat's card, a waiting
  chapter's Translate or Transcribe, the contents page's per-chapter press and Prepare
  all say it too. A recording or a film in credits — a minute each, any part of one a
  whole one, as `credits_of` counts — and a text "Uses none of your credits". Only where
  the figure is known where it is drawn: a recording whose length the page does not
  carry says nothing rather than a guess. And the description search on Add says no cost
  at all: it is a turn of chat, and chatting is included (2026-09-24).
- **The verbs follow the medium in two more places** (§6). The contents page's first
  press is Start listening or Start watching for a recording or a film, and the ready
  email's button is Read, Listen or Watch, chosen as its subject is. A scanned PDF offers
  "Read the 12 pages" and a post whose words are all in its pictures "Read the 3
  pictures"; "Also read" stays for a post whose caption was read.
- **An archived issue of the weekly is worded around its date.** "This week's" is said
  of the newest published issue only; an older one's hero reads "as it was on {date}".
- **On a hosted box a refusal never hands a reader the machine's words.** A status code,
  a curl exception, "install yt-dlp", "set OPENAI_API_KEY": the reader is told the
  `job.unreadable.*` sentence for what happened, and the detail goes to the log. On a
  machine somebody runs themselves the reader is the operator, and keeps the detail.
- **Every door says what is true of a closing account**: "This account is being closed.
  To keep it, email hello@targum.page." And an uninvited address is pointed at the
  waitlist while the front door is open.


### The arrival opens with a welcome, and says what is optional — 2026-09-28

David, trying the arrival as a new reader on the live site: "very weird to come and see
this as first screen. No welcome, no telling you where you are, no asking your name, just
a question!" And of the connector's card: "this makes it seem like installing the MCP is
mandatory. Make it very clear that it's optional", and "the skip and open buttons do the
same thing there, don't they?" They did.

- **A welcome comes first** — after the language, where that is asked, since it decides
  what language the welcome is in. "Welcome to targum", a line on what targum is, a line
  on what happens next, and **What should we call you?**, optional, asked only where an
  account can keep it; the greeting uses it at once. It asks nothing that has to be
  answered, so its press is **Continue** and there is no Skip.
- **The bars count questions and nothing else.** The welcome is not one, and nor is the
  connector's card: counted, "3 of 3" made it a step to get through.
- **The connector's card says it is optional**, three ways: "Optional" over it, a first
  line that says targum does not need it and that it can be done later from Learn, and a
  single press, **Continue**. The Skip beside it did what Continue did, and two ways past
  a card read as a card to get past.

The waitlist's pages had one heading for every answer, "the waitlist", over "Thanks.
Check your email and press the button in it." Each answer has its own heading now —
"You're on the list" (it was "Thanks for joining" until 2026-10-02), "Confirm your place",
"You're on the list", "You're off the list" —
and sentences a person would say. Each heading follows from the step alone, so the
answers that must not say whether an address is waiting still cannot.


### Russian is shown to somebody who may read it — 2026-09-28

"I don't want a non russian to see any russian. Figure out how to design this as such,"
David wrote of the arrival's first screen, which asked every new reader "What is your
native language?" and "Какой у вас родной язык?", and offered "Other · Другой".

**This amends "The arrival asks which language first" (2026-09-20, below) in one rule:**
it said the question is asked "of everybody who has never said … not only of a browser
that says Russian", because an olah's phone is as often set to Hebrew or English. The
question is now asked only where the browser gives a sign: one of its languages is
Russian, or a language of the countries where Russian is the language people share
(Ukrainian, Belarusian, Kazakh, Kyrgyz, Uzbek, Tajik). Everybody else starts on the
subjects and sees no Cyrillic anywhere in the arrival.

The reader that entry was written for still has a way in, and it is the front door's own:
**EN · RU**, in the card's corner, beside the step. Two Latin codes, so it shows no Russian
to anybody, and a Russian reader knows it on sight. It is drawn only where the question is
not asked and nothing has been said; pressing RU is the answer the question would have
taken — kept in the browser, told to the account, the page loaded again in Russian. The
signals that were already answers stay answers: a press on the front door's switcher,
the operator's mark on an invited address, the account's own rows.

What is not touched: a language menu a reader opens lists each language in its own name
(§12, 2026-09-14), because opening it is asking; the conversation's own question was
already asked only of a browser that says Russian.

And the level question reads **"How much Hebrew do you know?"**, with "You'll start there,
and we'll adjust as you mark words." under it; the third rung is "I can hold a simple
conversation", in the first person like the rest.


### The connector is met on the way in, and in four places — 2026-09-28

"We need to make sure the user understands the existence of the MCP and how to install it
earlier," David wrote, and chose all four places offered: the arrival's last step, a line
in the reader, a fuller banner on Learn, and before sign-up. What stood was "The connector
is a banner and a line in the foot" (2026-09-24, below): a banner above Learn's row and a
line in the foot. Since the arrival became a page of its own and opens a text directly
(the entry after this), a new reader could go days without standing on Learn, and the
banner was hidden while they answered — so the one announcement came late or never.

The rule that entry kept — **it goes when it has been taken up**, which the account
already knows — holds in all four. Each is drawn only while the connector is open
(`TARGUM_CONNECTOR`) and, inside the product, only to a signed-in reader with no
connection. And the thing each one does is the same: say in a line what a reader gets,
and put the address, with Copy, where the first step of installing it is one press.

- **The arrival's last card.** After the rung, one more screen, counted in the bars: what
  the connector is, the address and Copy, and "Learn more" to `/connect` in a
  new tab. The filled press is **Open** — the text the answers chose, as before, and §6's
  neutral verb, since the card cannot know yet whether it is read, heard or watched — so
  installing is offered and never stands between a reader and their first page. Skip
  does the same. It is not a question and asks for no answer; it is the one card in the
  arrival that tells rather than asks, and it is last so that nothing about it holds up
  the three that are asked.
- **A line in the reader, at every finish.** Under the count the offer already carries
  ("You already know 14 words in this one"), and in the same row: "Practise the words you
  marked in Claude or ChatGPT", and Connect. In answer to a press and never on load, and
  nothing above it moves — the third moment's manners (the entry "Three moments in ten
  minutes", below) — but not once: at every finish while the reader has no connection
  (David, the same day: "why can't we have it always?"). It goes when it has been taken
  up, which only the server knows, so the server says whether, in the answer the finish
  already asks for, and a page on the shared shelf carries nothing about the reader. The
  count beside it is still said once. A finish is the moment a reader has words to
  practise, which is what the connector is for.
- **The banner is a card.** It said one line and Connect. It says what a reader gets,
  shows the two steps — copy the address, add it in the app — with the address and Copy
  in a well, and links to every app's steps. Still above the row, still gone once
  connected, the cross still per-browser.
- **Before sign-up, it is mentioned lightly, once on the front door**: one line in the
  part about talking to targum, "It works in Claude and ChatGPT too.", and the way to
  `/connect`. A part of its own was drawn first and David took it out the same day
  ("remove this, and simply make a mention in the AI assistant section"). The point in
  the list under the headline came out on 2026-10-02: first thing on the page, Claude and
  ChatGPT read as what targum is built on ("oh so you're just another chatgpt wrapper"),
  where further down they read as somewhere else it goes. The invitation mail says it in
  a paragraph with the way to `/connect`. All of it only while the connector is open.


### The arrival is a page of its own, and a text they can follow — 2026-09-28

"This needs to be much prettier, delightful, and more inviting," David wrote of the
arrival, and then: "the what to work on is really weird to have on the page right away. I
think the onboarding step by step should be on another initial page." And having
finished it: "it didn't bring me to a reader — it should bring me to a reader at my level
that I'll enjoy."

**It is the screen at every width.** "The arrival is two questions" (2026-09-19, below)
kept it on the desk ground above the sheet at a desk, so that "somebody who ignores it
still has a text open", and made it the screen only under 40rem. At a desk that put the
fold, the rail and a framed reader under three questions a new reader had not answered,
and the first thing they met was a list of words they had never marked. Now nothing else
is drawn while it is up — the greeting, and the questions — at every width, and the last
answer (or the last Skip) opens the text as it already did.
The pill that opens the conversation keeps its corner (§13).

**It is one card, and it is the brightest thing on the page.** There is no sheet under
it to compete with any more, so the argument for leaving it on the ground is gone: the
question stands in a card at the sheet's corner (24) and the raised tier, a column
narrower than the page, with the question at 1.5rem. Where they are is said in words and
drawn as three short bars in leaf, since how far along is progress (§4); the words stay
for anybody not looking. A screen arrives with the desk's curve (§13) and nothing moves
under `prefers-reduced-motion`.

**A picked subject is on, and on is the primary.** The chips were quiet ink when picked,
after §4's "selection is quiet ink, never accent". The accent is the reader's brown and
§13 says the desk does not use it; what §13 gives the "on" state is the primary. A picked
subject takes the primary's tint, its text and a ring of it; an unpicked one sits on the
ground's tone inside the card. It is not filled: Next is the one filled press (§13), and
the chips are answers, not actions — a first cut that filled them put four primaries on
the page, and `test_pages_browser` refused it.

**The first text is at their rung, read off the text.** The rung picked a row by its
place in the subject's list — aleph the first, vav the last — so the one row filed under
a subject was every rung's answer, and "Just starting" opened a vav article. Now the rung
is matched against the rung a row was written for (`level.name`), the hardest at or
under it; a subject whose rows are all more than a rung past it gives way to the next
subject, because a text they cannot read is not one they will enjoy; and where no subject
is left the rung chooses from the modern shelf, as it already did for a reader who named
no subject — reach first and the voice after it, since the second moment (below) is found
on a page the reader can follow. A shelf that does not say its rung keeps the old rule.

### The words to know before a chapter — 2026-09-28

A reader may carry, above a chapter's first line, the words worth learning before reading
it (targum-internal#97): the Learning Biblical Hebrew Workbook's list at the head of a
passage. **Behind `TARGUM_PREREAD`, off**, because the card's gate — readers seen building
it by hand from the export — cannot be met while there are no readers, and David chose to
build it to be looked at rather than wait (2026-09-28).

- **The printed page's words, before the text rather than after it.** The rule is the
  printed edition's (2026-09-27, below): no names or numbers, the looked-up bands, a word
  only where there is a meaning to set beside it, the first sense. Ordered by how often a
  word comes round in the chapter, with the count typed as §7's multiplier; forty shown.
- **The reader's own words come off it, in the browser.** A page on the shared shelf is
  built once for everybody, so the page carries more than it shows and the script takes
  off what this reader has marked known or put aside. Nothing is asked of the server and
  nothing is fetched. Nothing left, nothing drawn.
- **Folded, flat and above the text.** One quiet line in the UI face with a count
  in the detail face; opened, the source at the reading size in its carried face and the
  meaning muted beside it as a translation at rest is (§9). A list on the page, not a
  card over it: the page's hairline, no shadow (§8). On pages, the first page only.
- **A `<details>`, not the fold's button** (`_fold.html.j2`), because it has no controls
  in its heading to protect and it opens with no script. Its summary is in the thumb
  registry.

### How French is said is drawn over the text, never into it — 2026-09-28

A French reader gets a switch of its own, **As said**, on `n` as the vowels are on a Hebrew
page (targum-internal#266). **Behind `TARGUM_FRENCH_IPA`, off**, until a person has read the
gold set its liaisons are scored against: the set was drafted by a model, and the card's
floor, a precision of 0.98, is only as good as the gold under it.

- **What it marks.** The liaisons every speaker makes — a determiner before its noun or
  adjective, a clitic pronoun before its verb, a verb before its inverted pronoun — with
  the consonant heard; every elision; and the final consonants nobody says. **An optional
  liaison is left unmarked**: natives make about one in five of them in speech, and a
  switch that marked them would teach a rule that is not one.
- **Drawn, not written.** Every mark sits on characters the text already has: a tie
  under the space a liaison crosses, with its consonant small above it in the UI face at
  the label size; the same tie under an elision's apostrophe; the silent letters in muted
  ink. The tie and the consonant are out of the flow, so switching moves no line, and
  since nothing is inserted every offset, every kept phrase and every saved word is the
  same with the switch on or off. A page's mute e is not greyed: the switch is about
  consonants.
- **Muted ink, not the accent** (§4). The accent is for what the reader has kept; a
  liaison is a note on the text, as a translation at rest is (§9). No hue, no underline.
- **The card says the word as it is said here**, in IPA, with its liaison consonant and a
  tie where it has one (*les* before *enfants* is /lez‿/), in the card's reading line.
  A word the lexicon has no reading for shows none, as `pronounce.sayable` would have it.
- **The switch icon** is a line diagram of what it does (§7): two letters and the tie
  between them.
- **The source is named at the foot** of any page that shows a reading: Morphalou, its
  licence and the one reading targum corrects, which the licence decision asks.

### A word in scripture names its accent — 2026-09-28

David approved it on 2026-09-28, with the technical terms (targum-internal#329). The
engine underneath was already built: `vocalize/trope.py` names every accent of the prose
system and divides a verse into its phrases, and since the same day the chanted Torah
keeps a clock for every word rather than one per verse.

The page already shows every mark the Masorah wrote. What a learner cannot do is read
them: a tipcha looks like a mercha turned round, and nothing on the page says which one
ends a phrase. The card is where a word is asked about, so the card is where the mark
gets its name. The page stays as it is.

- **One line: the name of the accent that rules the word, and its class.** "tipcha ·
  disjunctive", "munach · conjunctive" — the grammar's words, not a learner's gloss on
  them. Under the pronunciation line, in the card's own quiet style: muted ink (§4) at
  the card's own size. No icon, no glyph of the mark (the word above already shows it),
  no colour for the class, and no rank: "king" and "count" are the reference page's
  words, not the card's. A class drawn in two hues would put a second colour system on a
  page that has one.
- **Russian transliterates the name and translates the class.** The catalogue had no
  Russian names for the accents to reuse, only "знаки кантилляции" for the marks as a
  whole, and the names themselves are the tradition's Hebrew and Aramaic. So a name is
  transliterated from the English line's spelling ("типха", "закеф катан", "мунах
  легармей"), and the class is said in plain Russian, «разделительный» or
  «соединительный». Each name is its own key in the catalogue, so a better-established
  Russian set, if one is settled on later, replaces them without touching the code.
- **Only while the marks are shown.** With the chanting marks taken off (the ⋯ control,
  "Scripture has a third form of its text", 2026-09-01), or the vowels off with them, the
  line goes too: it would describe something the page is not showing. A text without
  cantillation never has it, and nor does a text that is not scripture.
- **The ruling accent, and nothing that is not one.** A word carrying two names the one
  that governs it, its strongest disjunctive. Meteg shares silluq's codepoint and is not
  an accent, so it is never named. A maqaf pair is one unit and names the accent of its
  last word, which is the one it is chanted to.
- **The poetic books get no line.** Psalms, Proverbs and Job outside its prose frame are
  accented in another system, and a prose name on a psalm is wrong with a straight face.
  No line, rather than an approximation, until that system has a table of its own.
- **The line is where "hear the phrase" will go, and is not a control yet.** The phrase is
  the run of words one disjunctive closes, the conjunctives leading up to it included,
  and its sound is their clocks, first to last (`Part.phrase_spans`). Playing it on a tap,
  and lighting the phrase while it plays, is its own entry when it is built; until then
  the line is text.

### The Tanakh map is the knowledge ramp, and Aramaic is off it — 2026-09-28

`/tanakh-map` draws every chapter of the Tanakh as a square (targum-internal#144), shaded
by the share of its running words the reader has marked known. The issue asked for the
ramp's steps and the Aramaic treatment to be written here, since the mockup's four-step
leaf fill never was.

- **The ramp is the charts' own four leaf steps** (`--step-1` … `--step-4`, words.css),
  and a fifth tone under them: a chapter measured and not yet within reach is `--rule`,
  the "nothing yet" the day strip already uses. The turns are **50, 75, 90 and 95%** of
  running words (`coverage.MAP_STEPS`), packed at the top because running words climb
  fast: the commonest hundred dictionary forms are about half of any chapter, and 95% is
  where reading goes on without stopping. A share is rounded down, so a square and its
  card never disagree across a turn.
- **What is not on the Hebrew scale never wears a leaf.** Aramaic — Daniel 2–7, Ezra 4–6
  and 7 — is the charts' `--off`, named in the legend and the card as not measured yet,
  and is shaded from an Aramaic list only once there is one. A book the library does not
  have is a dashed outline with nothing in it and no link: unavailable, never 0% known.
  A square not yet shaded — signed out, or before the answer lands — is a hairline.
- **This week's portion is ink**, a ring inside the square so the shade under it still
  reads.
- **A chapter read through keeps its shade and wears a check inside it** (2026-10-08,
  David). It was solid leaf, which is the colour of 95% known, so a chapter read and a
  chapter nearly known looked the same; the check is ink on the pale steps and the card's
  tone on the two deep ones, and the legend's swatch wears it too.
- **The squares are pointed at, not pressed, on a phone.** At seven pixels a square
  cannot take §8's 44px without taking its neighbours' taps, so under a coarse pointer a
  tap shows the card and the card's **Read**, tonal, is the press and is in the thumb
  registry. With a mouse the square is the link. The keyboard meets the map as one stop
  and walks it with the arrows, rather than as 929.
- **A card, not the desk.** The map stands on a card because `--rule` and the first
  step are too close to the desk's ground to be told apart on it; the chapter's card
  floats at the foot of the window, a floating panel's tier (§13).

### The back office is four tabs — 2026-09-28

*(Superseded on 2026-11-17 by "The back office is an overview, a list of readers and a
page each", above.)*

"The back office has so much going on now, time to organize into menus and tabs," David
wrote, and chose the shape: **People** (the waitlist and its door, accounts, the last 30
days), **Traffic** (visitors), **Shelf** (proposed and wanted), **Operations** (services
and balances, incidents), on one page and switched in place, with no counts on the tabs.
Above them, one line says whether anything needs doing: how many wait, visitors a day,
accounts active, incidents. The open tab is named in the address, so a form's answer
lands on it; the panel's id is not the tab's name, so the browser never scrolls past the
tabs to reach it. Without the script every panel shows, as the page always did.

Each person is let in by hand (David, the same day): a **Let in** on every row that
confirmed and has not been let in, beside the batch's "Open the door", and the row says
the date once they are. The state is said as what it is, "Confirmed their email", because
`on` read as let in and nobody had been.

The Visitors headline is a rate, "about 3 visitors a day this week", because the sum of
thirty days' visitors read as that many people. What counts as a visitor is `visits.py`'s
to say: a browser's own page load, signed out, not from an address signed in the same
day, and not a crawler or a probe.

### The back office says who to write to — 2026-10-15

With the first readers in, David wanted the back office to say what people do, where
they stop and what brings them back, and to be something that helps targum grow rather
than a set of tables. People now opens on three things, in this order:

- **Follow up.** The people worth a note from the operator today, oldest first, with
  the reason in a line and the press beside it: someone let in who has not signed in
  gets **Send again** (the invitation, once more); someone who joined, opened one text
  and kept nothing, or who has not read for five days, gets **Write**, which opens a
  mail from the operator's own address so a reply reaches a person. Only what clause
  3.2 of the privacy notice holds is read for this — texts opened, words kept, days
  read, signed in or not — never the record of use, the titles or the words.
- **Each week's readers.** The people let in each week, and how many signed in, opened
  a text, kept a word and came back on another day. Came back is "2 of 5" out of those
  who have had the chance, and "too soon" for a week that has not.
- **How far readers get.** Each part of targum, and how many readers have used it at
  least once, as "3 of 8", never a percentage: one person is twenty points at this size.

Below them the waitlist keeps only those still waiting in view, with everyone let in
folded under **Let in (n)**, and the last thirty days became one row per reader with a
cell per day, since a column per reader stopped fitting at ten.

The operator's own addresses are counted nowhere on the page. They are a setting on the
box, `TARGUM_OPERATORS`, compared with any `+tag` and Gmail's dots taken off, so the
public code names nobody. The privacy notice changed first: clause 3.2 now says the
operator may see those counts per account and write about them, and 3.7 that the reach
and the weekly table are counted with no one in them.

### One foot, for the site and the app — 2026-09-28

The site had two feet, the app's and the one the public pages wore, drawn by six
stylesheets into six slightly different rows of small links. David asked for the foot
to be designed once for everything, with X added, and chose each part:

- **The lockup and two columns.** The mark and the name, the landing's one-line
  description under them; at the far edge, **targum** (About, Install MCP, Source) and
  **Follow**. A thin line under them carries © and the licence, Privacy and Terms, and
  EN / RU on a public page. A **Read** column (Library, the weekly, the parasha, the
  daily cycles) stood between them for the morning and came out the same day (David):
  the foot is for targum itself, and the reading pages have their own ways in.
- **Plain names.** "What's built" is **About** and "targum in your AI" is **Install MCP**
  (David, 2026-09-28). `/connect` still explains what MCP is for somebody who has never
  added one; the foot names the action.
- **Social accounts as §7 glyphs.** X, Instagram and LinkedIn are drawn as the
  interface's own icons (16 units, a 1.4 stroke, round caps, no fill), in ink, never in
  the platforms' colours (§10), with the name as the label. X is `@targum_app`, because
  an X handle cannot hold the domain's dot.
- **The waitlist is a line**, on public pages only, while the front door is open: the
  call to action's words in ink under the description, not a second button under the
  page's own. **Sign in is under it** (David, 2026-09-28), quieter: the two doors
  together, the new reader's first.
- **It links only to pages that answer.** Install MCP while the connector is open, the
  legal pages once they are published, the waitlist while the front door is.

One file draws it (`_site_foot.html.j2`), and it carries its own stylesheet
(`foot.css`), with every token's value written beside it, so it looks the same under
the landing's sheets, the reader's and the desk's.

### "Met" means a section you finished — 2026-09-28

The word card can say where a reader has met a word ("met in Jonah 1:4, Ruth 2:1 and 6
more"), how often it comes round ("4× in this text · 241× in the Tanakh") and how many
words of a verb's root they have met ("6 words from כ־ת־ב met, 3 known"), with the root
the way in to those words (targum-internal#95, #96). It is a line that tells somebody
what they have done, so what it claims is set down here.

- **Met is inside a section the reader finished.** Not a text opened — Genesis is one
  document, and opening it is not meeting fifty chapters of words — and not a word
  marked, which has no place. A chapter read and never finished is not claimed: the
  line undercounts rather than tells a reader they did something they did not.
- **The page the reader is on is not a place they met the word.** They are meeting it now.
- **A verse is named by its reference; anything else by its title, once.** A recording's
  "part 1:2" and a page's "p1" name nothing a reader would know. Three places are named,
  latest first, and the rest are a number.
- **Nothing with nothing to say.** A count of zero, a root with no word met, a text not
  built on this box: no line, never a zero and never a guess. The root is a plain word,
  as it always was, until there is a word of it to open.
- **It is metadata, drawn as the register line is**: muted, a line each, Hebrew in its
  own `bdi`. The root, where it opens something, is drawn as the other ways on its line
  are — accent with a hairline — and is in §8's thumb registry.
- **Behind `TARGUM_OCCURRENCES`, off unless the box says so.** Both cards were gated on
  readers — Biblical readers reaching the modern shelf, the card being where readers
  linger — and that gate cannot be met with none; David had it built behind a switch
  instead (2026-09-28). Off, the card is byte for byte what it was and asks nothing.

### The weekly, the parasha and the dailies are drawn as the front door is — 2026-09-27

*(Retired 2026-10-09: a series is one page of the desk, for everyone, signed in or not —
see "A series is one page of the desk, for everyone". Kept for the history.)*

"Parasha and dailies and weekly digest pages should be updated to fit design of rest of
website," David wrote, "and call to action would be to join waitlist." They were the last
public pages still drawn the way the front door was drawn before #69: a masthead with a
quiet Sign in, a serif headline, an ink band with a picture on its other half, and an
inverted door at the foot asking a stranger to sign in to an account they could not yet
have.

Now they are drawn as the landing is, from the landing's own parts:

- **The bar is the landing's** (`_front_bar.html.j2`, which the landing includes too):
  glass, sticky, the lockup, the landing's places, EN / RU, Sign in, and **Join the
  waitlist** as the one ink call to action (§9). **On a phone it keeps Sign in**
  (targum-internal#528, 2026-10-24): under 30rem the places go, the gaps tighten and the
  language shows only the code you can press, and under 23.25rem the language goes to the
  foot. Sign in and the waitlist stay on the one line at 320, each with its 44px reach.
- **The hero is the landing's**, on the desk's ground (§13): the chrome's sans at the
  landing display step (§5), the lede under it, and the waitlist's form
  (`_join_form.html.j2`) with the line that says what happens next. Reading is the second
  thing, a tonal button to the frame below — the text needs no account, keeping a word
  does, and the waitlist is the way to that.
- **The picture stays, as a card.** The scroll, the codices and the Gaza floor are still
  the rule of "a picture of a thing" (2026-09-01, below); they now stand beside the
  headline as a card raised by its shadow instead of as the other half of an ink band.
  The band's one inverted block went with it, and so did the door's. The weekly's stack of
  front pages stands on the desk bare, as it did (2026-08-31).
- **The page ends on the waitlist** (`_front_join.html.j2`), the landing's own closing
  section, where "Keep what you learn" and its Sign in stood.

Everything between the hero and the foot — the levels, the aliyot, the frame, Why targum,
Made honestly — keeps its structure and takes the chrome's face for its labels and section
titles. `front.css` carries the landing's values under `body.front`, because `reader.css`,
which these pages still load, means something else by `.bar`, `.hero` and `.label`; where
the two copies differ, `landing.css` is right.

### The week's sheet is a download — 2026-10-04

Download PDF on a portion (targum-internal#415): in the ⋯ menu of its reader, and a tonal
button beside Read on its public page. It is the sheet `targum export mikra` prints, set
on the box when pressed. Everything under "The week's sheet is the edition, twice" holds.

- **Signed in, the list is the reader's**: the words they looked up this week, or kept,
  as the command gives them. Signed out, the sheet has no list and is in the language the
  page answers in.
- **The plain sheet is kept and a reader's is not.** The one with nobody's words on it is
  the same for everyone in that language on that paper, so the box keeps it; a reader's
  is set each time and kept nowhere, because a file of their week on the box would be a
  second copy of their record.
- **This week's portion takes this week's haftarah and date**, as the page does; any other
  portion takes its own haftarah and no date.
- **Onkelos where the shelf has it**, the reader's language beside the portion where it
  does not, and the paper does not say which.
- **A sheet that cannot be set is one sentence**, "We can't make the PDF right now. Try
  again in a minute.", whatever the reason — no Pango, a corpus built before the sheet, a
  press that ran past its time. The reason is in the log.
- **The paper is the page the reader was on** (David, 2026-10-04). The link carries the
  view: the companions on and in their order (a translation by its language, Onkelos as
  `targum`, Rashi as `rashi` once the shelf carries him), the vowels and the te'amim, beside
  or under, the marks on or off, and this aliyah or the whole portion with its haftarah.
  Each default is the reader's. `/parasha` has no reader behind it, so it asks the few
  choices that change the paper in a row of boxes beside its button, ticked as the reader
  opens. *(Since 2026-10-09 `/parasha` is a page of the desk, and its PDF is
  one quiet press with those defaults; the boxes went with the landing — §12, "A series is
  one page of the desk, for everyone".)*
- **It is ours, quietly.** The lockup once, small and centred over the first title with a
  hairline under it, the way a publisher's name stands on a chumash's title page; the mark
  at §2's 4 mm and `targum.page/parasha/<slug>` at the foot of every page, in the page
  number's ink; §4's paper behind it all. The wordmark is set in the page's reading face
  rather than taken from `lockup.svg`, whose live text names a face the box may not have.
- **The words being learned are lit as the reader lights them**, leaf at the step's wash
  with the hairline under it, and their meaning stands just above the word, small, in
  the chrome face and muted ink, the first time the word comes in an aliyah. Known words
  are plain. Signed out there is nobody's list, so the words in the looked-up bands get
  their meaning above them and nothing is lit. A meaning is the reader's own, else the
  text's glossary, cut to a first sense that fits; where there is none the word is lit
  and nothing is set above it — paper never buys a meaning. Above the word rather than
  in ruby: the typesetter does not lay ruby out, so the word and its meaning are one box
  whose baseline is the word's, and the lines are set a little further apart to hold it.
  The box is as wide as the wider of the two, so a long meaning moves the next word
  along rather than printing over the next meaning; and with meanings on, every line of
  the text is one height that already holds one, so the column keeps one rhythm whether
  a line carries a meaning or not (2026-10-05). Without them, the reader's leading.

### A text can be printed, and the page is the reader's — 2026-09-27

`targum export pdf <folder>` sets a reader's edition on paper (targum-internal#105). The
readers who most want the weekly portion cannot use a screen on Shabbat, and paper is the
one form of the product that does not ask them to. Nothing in this file spoke of print
beyond the mark's minimum size, so what paper takes from the rules above is written here.

- **The page is the reader's, not a new design.** §5's faces, sizes and leading, §4's
  paper and ink, the parallel mode's two columns and 2.5rem gutter, the verse number in
  the margin in the detail face. Under rather than beside is the interlinear mode's rule.
  The values live in `assets/print.css`, which `test_brand.py` reads like every other
  stylesheet.
- **The Hebrew face is carried, as the reader carries it, and chosen by the same rule:**
  what the text holds, not the shelf and not the switches. Scripture prints with its
  te'amim, because the reader shows them until they are turned off; `--no-accents` and
  `--no-vowels` are the reader's two switches, set once.
- **Paper keeps nothing the reader presses.** No bar, no card, no player, no colour for a
  kept word — a hue on paper is a hue with nothing to answer it. The one thing added is
  what a card would have said: after each chapter, its words and their first sense, each
  word once, where it first appears. The words a reader has not marked known where the
  command is told whose edition it is (`--for`), and the looked-up bands where it is not.
  A word with no meaning yet is left off, because paper cannot offer to look one up.
- **Chapters run on.** A reader turns a chapter at a time; a printer should not spend a
  sheet on a title and a byline.
- **The week's sheet has a button; the edition does not yet.** A control belongs in the ⋯
  menu and asks for a server that can set the page. The portion's reader has one since
  2026-10-04 (below); any other text's edition is still the command line's.

### Mail is drawn, and fetches nothing — 2026-09-27

Every mail a reader can receive was plain text until today, on the argument in `mail.py`
that "it is a link and a sentence; anything more is a thing to maintain and a reason to
land in a spam folder". That held while the sign-in link was the only mail. There are
seven now: the sign-in link, two confirmations (the waitlist and the Weekly News
Digest), the invitation off the waitlist, the digest itself, a followed series'
instalment, and a build that finished while the reader was away. Several of them go to
strangers who have never seen the product. David asked for them to be designed, and
chose HTML for all seven.

- **Every mail is HTML with a plain-text alternative**, sent as multipart/alternative.
  Both halves are drawn from one list of blocks in `letters.py`, so they cannot say
  different things. A link in the text half is on a line of its own, and both halves go
  as base64 wherever they are not plain ASCII, so no encoder breaks the token.
- **The frame is the desk (§13).** The ground is the desk, the mail is one card of at
  most 600px on it, the text is ink in the chrome's sans (named, never fetched: the
  fallback stack is what a mail client shows), links are teal, and the one call to
  action is an ink-filled pill (§9). A text's own title is in the reading serif, and
  Hebrew is `dir="rtl"`. In plain text, English leads and a Hebrew title sits in an
  isolate (see "The Hebrew-first audit" below).
- **The logo is in the mail, drawn and not loaded.** The mark's two columns are table
  cells with a background colour, the translation column 3px lower, in the mark's own
  paper values (`#201e1b`, `#a5824f`). The wordmark beside them is live text in the
  reading face at 600, lowercase. Gmail and Outlook strip inline SVG. A CID-attached
  image would fetch nothing, but many clients show it as an attachment, so it is left out.
  *(The columns are the app's ink and gold since 2026-10-09 — see "Every mail is the
  board's".)*
- **It fetches nothing.** There are no images, no remote stylesheets or fonts, no
  tracking pixel and no redirecting links. That is the readers' rule (§13, "What stays
  the reader's") applied to mail. The provider's open and click tracking stays off,
  because one adds a pixel and the other rewrites every link. `test_mail.py` pins it.
- **Light only.** The mail declares `color-scheme: light only`, because there is one look
  (see "There is one look, and it is light" below). A client that inverts anyway gets a
  palette that survives it: nothing is an image of text.
- **The digest and the series are lists, and say so.** They carry `List-Unsubscribe`,
  RFC 8058's one-click `List-Unsubscribe-Post` and a `List-Id`, a stop link in the foot,
  and a slot for a postal address that stays empty until one is configured. The other
  five are transactional or asked for once, and carry none of these.
- **Daily series are not mailed.** A daily cycle's instalment lands on Learn and in the
  bell, but a mail every day is the ping a reader deletes an app over (Dmitry,
  2026-09-16). Weekly or slower is mailed. *(Reversed 2026-10-09: everything new comes in one mail a
  day, the cycles included — see "Everything new comes in one mail a day".)*
- **The digest has one public name, Weekly News Digest** («Недельный обзор новостей»),
  in its subjects, pages and strings. "the weekly" is the team's word, which §6 names as
  the public-page failure mode. מבט השבוע stays as the issue's own Hebrew masthead.
- **A long build still mails its owner unasked.** After three minutes it mails, in the
  reader's language, and says why: "your text took more than a few minutes to build".
  David kept it.

### An editor settles a reader's proposal — 2026-09-27

A reader's correction is a proposal until somebody with standing settles it
(targum-internal#164: "not a vote"). Until now that somebody was the author. A paid
editor is the second hand with standing, and their verdict closes a proposal just as the
author's does. David, 2026-09-27, targum-internal#354.

- **The flow.** `targum corrections --proposed` lists the queue; `targum settle ID
  --accept|--reject --by editor --editor NAME` settles one. Accepting applies the meaning
  and refusing changes nothing, whoever presses. Either way the proposal leaves the
  queue and cannot be settled a second time.
- **How an editor is counted.** The decision is a row of its own, `who = "editor"`,
  `licence = "targum"`, under the editor's pseudonym (`Store.editor_judge`: their name,
  folded and salted the way a reader's account is). So a proposal an editor accepted is a
  reader and an editor agreeing, two judges in `Store.agreed`; two named editors are two
  judges; one editor twice is one. An editor left unnamed is counted by role, so every
  unnamed editor is one judge. A refusal never reaches the gold set, whoever made it.
- **The default stays the author.** `--by` defaults to `author`, so a settle with no hand
  named is the author's, as it always was.

What it does not change: a reader still cannot settle, and a model is never a judge.


### A haser word counts as the male word the reader knows — 2026-09-27

The press card's "You know about 6 words in 10 here" (*an exact percentage since
2026-10-29, "How much of a text you know is an exact percentage"*), and the number the chat ranks
articles and feed items by, come from `level.known_share`: the text's tokens, bare of
points, against the reader's known forms and the commonest words. Taking the points off
a pointed page leaves ktiv haser (ארועים), while the common words and most of what a
reader marks are ktiv male (אירועים), so a reader who pasted a vocalized page was told
they knew less of it than they do. David, 2026-09-27, targum-internal#349.

- **The tight rule.** A token counts as known when putting back an inner vav or yod —
  only those two letters, only insertions, never at the first or last letter — gives a
  known form, with or without a prefix or two peeled first. No letter is ever dropped
  from the known side: the loose rule that ignored vav and yod on both sides is out.
- **Only on a token that came with points.** Haser is what taking the points off leaves;
  an unpointed page is written male already, and there the rule would only add
  collisions (קם for קיים). An unpointed page measures exactly as it did.
- **Measured locally, against the common words alone:** Genesis 40.0% to 43.6%, Ruth
  40.3% to 44.0%, Avot 50.8% to 53.5%; across the 102 pointed texts on the laptop's shelf
  the lift is 0.9 to 6.5 points, median 3.2. The 1948 declaration, unpointed, is 39.9%
  before and after.

What it does not touch: `coverage`, the figure on the library shelf and a built text,
which intersects dictionary forms and has no spelling problem.


### What we inferred says so — 2026-09-27

Everywhere targum has an answer it is not sure of, it has picked between two things: say
it flatly, or say nothing. `pronounce.sayable` refuses a word with no vowels because "a
wrong one is a lie told with confidence"; the roots, the Onkelos senses (a hand table and
a verse name, because spelling alone was 42–70% right) and the cast oracle stay silent
for the same reason. The pronunciation line on a word card goes the other way. Where the
text carries no mark for the stress, phonikud puts it on the last syllable, the card
prints that as fact, and it is right about two words in three. And on the modern shelf
the vowels it reads from were themselves put there by the menaked, not by the source.
There is now a third option: **the answer, shown, with "inferred" beside it.** David,
2026-09-27, targum-internal#323.

- **The first uses are the stress and the vowels, on the pronunciation line.** The
  reading is followed by the word "inferred" («выведено» in Russian; the interface's own
  word in each language it speaks) when the stressed syllable was guessed rather than
  read off a mark, or when the pointing came from the menaked rather than the source.
  The IPA itself is unchanged. A text whose vowels the source carried — the Tanakh,
  Sefaria's vocalized editions, Ben-Yehuda where the source pointed it — keeps its vowels
  unqualified; only its guessed stress can say "inferred".
- **Today that is every guessed stress, and it is shown now.** No stage in the build has
  a calibrated confidence on stress (#318 measured Jev and did not adopt it), so every
  stress phonikud defaulted says "inferred" — on modern Hebrew, most words. That is the
  honest state of the card, and it is shown as it is rather than held back until a better
  source makes it rarer.
- **Tapping "inferred" says what the text left unmarked,** on a line under the reading in the card's
  own quiet style: "The text doesn't mark the stress, so we inferred it.", "The text has no
  vowels here, so we inferred them.", or "The text marks neither the vowels nor the
  stress, so we inferred both." The same words are its accessible
  name, so a screen reader hears them without the tap.
- **What it looks like.** One word, in muted ink (§4), at the card's own size, after the
  thing it qualifies and outside it. Never a number, a percentage, a bar or a scale;
  never clay, sun or any hue that reads as a warning; no icon, no question mark, no
  italic. It is a word in a sentence, not a state.
- **What decides it: one bar, precision 0.95.** Where a stage has a calibrated
  confidence — measured in `evals/ledger.jsonl`, precision rising as the confidence does,
  as Jev's did on stress in #318 — the stage records, beside its ledger row, the
  confidence at which its measured precision reaches 0.95. An answer at or above it is
  shown plainly; an answer under it says "inferred". The bar is the same for every stage.
  Where no calibrated confidence exists, the only distinction is whether we guessed it or
  read it from the text, and every guess says "inferred". The bar lives in this entry and
  the thresholds beside the ledger, never on the page.
- **What never gets it.** Anything read off the text's own marks: a stress from
  phonikud's mark (U+05AB) or a placed Masoretic accent, the nikkud a source carried, a
  qamats qatan marked as one (U+05C7). Counts, which are not guesses: known share, words,
  time, days. And public pages: the landing says what the product does (§6), and
  "inferred" belongs beside the answer it qualifies, inside the product.
- **It only replaces silence or a flat assertion.** It may not be added where the answer
  is already certain, and it is not a softener for copy. A guess shown flatly today moves
  to "inferred" when its use is added here. Silence keeps a stricter rule: a guess that
  today shows nothing may come out only with a calibrated confidence and its threshold
  behind it. For anything with no number under it, `sayable`'s rule stands.
- **Each new use is an amendment to this entry.** A sense, a root, a cast, a guessed
  qamats qatan: each names its confidence and its threshold before a card says
  "inferred" about it.

The word was "probably" until David changed it the same day: "probably" hedges without
saying what was uncertain; "inferred" says what happened.

This fits the positioning, which shows the machinery to readers who want it, better than
silence did, and it keeps the voice: we say what we did, in one word, and do not
apologise for it.


### A figure on Your Progress that can fall — 2026-09-27

Every figure on Your Progress only rises, because every one counts marks; §12's entry on
the streak calls that "the property the whole ledger is built on". Dmitry Z asked
(2026-09-16) for "visible honest progress tracking", and a count that only rises cannot
say how reading actually went. So one panel, **What you knew of what you read**, draws the
share of the running words in each month's finished sections that the reader had marked
known on the day they finished each one — and it is allowed to fall.

What keeps it honest is that nothing recomputes it. A finished section is measured once,
when its row reaches the account, against the ledger as it stood that moment, and kept (the
`reading` table); a word marked today does not reach back and lift August. It departs from
"the server only hands over the page" for the reason Time and words does: it is the
account's reading of its own record, so it is absent signed out, and absent, not nought.

What it keeps to: said as a count in ten ("In August you knew about 7 words in 10 of what
you read"), never a percentage, a level or a score (§6); one hue, leaf, whichever way the
line goes, because a fall drawn in clay would be the verdict the page refuses to give. When
the latest month is lower, one sentence names the reason — the text had more words new to
the reader — without apology or encouragement. Under three months there is no line, and
the page says what would draw one. Nothing before it shipped is backfilled: the line starts
the day it lands, and the note says so. targum-internal#291.


### A post keeps its shape — 2026-09-27

A post pasted from Instagram arrives as a post, not as three paragraphs with a title
(targum-internal#157–#159). David chose Instagram first on 2026-09-27; X and TikTok follow
the same rules when their doors open. The shape is redrawn in targum's own type and
palette. The platform's chrome is not.

- **What is kept.** The author's handle, and their name and the day it was posted where
  the post gives them; the pictures in the post's own order, or its film; the caption. The
  caption is the text: segmented, tappable and translated like any other reader text,
  with its line breaks kept, because a caption's lines are how it was written.
- **What is not.** No platform logo, no platform colour, no like, comment or share button,
  no counts. A button that cannot act on the platform is a lie, and a count is a number
  about a moment that has passed. Hashtags and mentions stay where the author put them and
  are not glossed or counted as vocabulary: they are names, not words.
- **Where it sits.** The post's head (the author's picture, their handle, the day)
  takes the title's place at the top of the reader, and the pictures follow as a row the
  reader swipes, each 1:1 or 4:5 as posted, never cropped to a card. A reel is the film
  panel "A reader that carries moving pictures" (2026-08-31) already draws, at 9:16. The
  bar, the tap, the card and the audio are the reader's own and unchanged.
- **Nothing is fetched.** The pictures are carried in the page as webp data, as covers
  are, and so is the author's own picture, small, in a disc. Where the post gives none the
  disc is their first letter, as a text with no picture wears its letter on the shelf
  (David chose the picture over the letter on 2026-09-27). One link home, "On Instagram",
  is the one outbound address the post adds to the allowlist `test_render.py` pins.
- **Always private.** A post is its author's, with no licence granted: it lives on the
  reader's own shelf and nowhere else, never the catalogue and never the shared shelf.

Amended 2026-09-27 (targum-internal#158), for a reel: **a film's text is what was said,
and its caption follows it.** The head is the same head, the film is the film panel, and
the transcript is the rows the film follows. The caption the author typed is still text,
tapped and translated, but it is a second item under the transcript with "The caption"
named once where it starts — never above it, where it would be read as the start of what
was said and would push the transcript onto a page of its own. The head's "On Instagram"
is the film's one way home, and the bar's own link home gives way to it.

Amended again the same day, for a TikTok: **a TikTok is a reel's shape**, 9:16 in the
film panel, the transcript its text and the caption after it, and its head says "On
TikTok". TikTok gives no author's picture without a fetch of its own, so the disc wears
the first letter of their name.

Amended 2026-09-30, for a Facebook video: **a Facebook video is a reel's shape too**, "On
Facebook" in the head. Facebook gives a page's name and a number, and no handle anybody
knows a page by, so its head carries the name and the day and no "@" line; the disc wears
the name's first letter. A post brought by hand is not yet taken from Facebook: most of
what is posted there is words, at addresses the video door does not read.

And for X, the same day: **a post on X is a post's shape, and a thread is one post an
item**, each with its own photos under its own lines, in the order written, "On X" in the
head. The thread is read back from the post pasted to its start, then on
through the author's own replies as far as X shows them to somebody signed out, and it
stops at the first post by anybody else. X shows only part of a thread that way, so where
some of it may be missing the card says so under the head, "Some of this thread may be
missing. The rest is on X.", and never passes a part off as the whole (David asked for
the forward walk on 2026-09-27). The door is built and **shut** (`TARGUM_X`) until David arms it, because X's
terms forbid collecting its posts by automated means and the box fetching one is
targum's act.

Amended again the same day, for a post brought by hand (targum-internal#158; David chose
to build it on 2026-09-27): **a post targum cannot fetch is typed in, and arrives in the
same shape.** "Bring a post" on the Add page takes the box's place while it is open, so the
page keeps one filled button. It asks where the post was posted (Instagram, TikTok or X),
the handle, the name where the post shows one, what it says, its pictures in their order
or its one video, and its link where the reader has one. The link is kept only in its
platform's own shape; without one the head draws no way home. Nothing is fetched to fill
the rest in: no day, because nobody was asked for one, and no face, so the disc wears the
first letter of the name (an avatar upload was left out as one more field for a letter
that already does the job). A video is a film post, its transcript the text and the typed
words its caption. The pictures are drawn as brought; the words in them are read only when
the reader presses "Also read the pictures", the Instagram post's own press, charged the
same way. Private, like every post.


### A level that spreads, a Russian name, and a definition that steps back — 2026-09-27

A design and QA pass (targum#435) measured four things on the live shelf and put them to
David, who chose each (targum-internal#372–#375).

- **A text's level is read at 90% of its running words, not 95%.** At 95% the rung fell
  past wordfreq's list for nearly every real text: 153 of 186 levelled Hebrew texts read
  Vav · C2 and "On the bus", seventeen words, read Hey · C1. A list of spellings misses
  what a reader's lemmas are, and a label that says C2 of everything says nothing. At 90%
  the scenes land at gimel. The other tenth is what the dictionary one tap away is for.
  This amends "The shelf says what a text is at a glance" (2026-09-24).
- **In Russian the place is «Ваши тексты», and «Тексты» where «Ваши» drops.** «targum»
  alone, on a phone, was the wordmark's own word two inches from it, because targum is not
  declined. English keeps Your targums and targums. This amends "One name" (2026-09-25)
  for Russian only: one name in each language, not one name across them.
- **What's a targum? is whole until the reader has finished a text,** then one line that
  opens it. On a phone it was the first screen of every visit to a shelf of seventy.
  This amends "A targum is shown" (2026-09-26), which drew it always.
- **At a desk a letter tile is a strip (16:5); a picture keeps 16:9.** On a shelf of
  uploads most of the desk was beige boxes with one letter in each. This amends "At a
  desk the shelf is cards" (2026-09-26), whose letter still stands, smaller.

The series fold reads its title with pointing and direction marks left out, counts a
Hebrew numeral (פרק כג), knows S01E02 and a second marker ("Part 2 – Chapter 3"), and
asks a stem to be a name, two words or eight letters: "The" before "Chapter 11" is none.


### Your targums has tabs, says what a targum is, and folds a series — 2026-09-26

David, on Your targums at a desk: "I want this page to be designed more delightfully, and
easier to navigate. It should include tabs with 'all targums' 'your uploads' and
'playlists' also it should define a targum more clearly and prettily." Asked, he chose
each of the following.

- **Three tabs: All targums · Your uploads · Playlists.** All targums is everything
  "Yours and everyone's" (2026-09-25) put here. **Your uploads is only what you brought**
  — pasted, uploaded, photographed or linked — and not a Library text you built or a
  shared one you opened. A build in progress is in both. This does not bring back the
  Library's Your uploads tab: the Library is still everyone's, and this is a view of
  yours. Playlists is a link to /playlists, which carries the same three tabs with
  Playlists chosen and lights Your targums in the nav, so the three read as one place.
  Underlined tabs, as the Library's are. *(Superseded 2026-10-09: tabs are tinted pills —
  §12, "The boards are the desk", 2026-10-09.)*
- **A targum is shown, not only said.** The line "an interactive bilingual text,
  optimised for language learning" gives way to one sentence and a drawn example: a
  Hebrew line, its translation under it, and one word tapped, with its card. Drawn in
  type and the palette, never a picture file, so it costs the page nothing to fetch. The
  example is Hebrew whatever the shelf's language: Hebrew is the product's first language
  and the word it is named for.
- **The shelf can be sifted.** Chips for All · New · Started · Finished, each with its
  count and absent at nought (a pressed chip stays, at nought, while it filters); a search over the title and its English; and an order —
  last read (the default, as before), recently added, easiest first, or most known. They
  are drawn only on a shelf of six or more: on a short shelf they are questions nobody
  asked.
- **At a desk the shelf is cards; on a phone it stays rows.** The same row, laid out as a
  card from 64rem up, with the picture as its head. A text with no picture wears its
  letter large. Nothing a row says is dropped from the card.
- **A series is one row until you open it.** This amends "one row per text in each list"
  (2026-09-25). Two or more texts whose titles share a stem before an episode marker
  (*פרק 63*, *Part 2*, *глава 3*, *#4*) fold into one row with the stem as its title, how
  many there are and how many are finished, and a stack drawn behind its picture. Pressing
  it shows those texts alone, in episode order, with a way back. It is read off the title
  because nothing else says what a series is; a title that does not follow the pattern is
  its own row, which is what it was before. A search or a chip looks inside a series, and
  a series left with one text is that text's row.

What it does not overturn: a row still says the seven facts of 2026-09-24, a build is
still a row from the moment it starts, the trash is still at the foot, and Learn's cards
draw the same rows without any of this.

Amended 2026-09-27 (targum#435), from a design and QA pass: the chip says **Started**, the
word the row's own status uses, rather than Reading, so one state has one name. The tabs
stand under the heading and **above** the definition, so they are in the same place on all
three tabs (Playlists draws no definition), and a reader with nothing on the shelf still
sees the definition and the tabs. A row's press is its title, stretched over the row, so a
keyboard can reach it.

Amended 2026-10-08 (the calmer-surfaces boards PlaylistsTab and SubsTab; David), now that
this page is home ("Home is Your targums, and Continue leads it"): **four tabs, Recent ·
Playlists · Subscriptions · Uploads.** Recent is what All targums was — everything of
yours, last read first; Uploads is Your uploads, renamed with the word the product uses
for what a reader brought ("Uploaded by you", "Uploaded 2 days ago" on a row). Playlists
is still its own page wearing the strip. **Subscriptions is new and answered in place**:
the series that come out on their own clock, each with its switch, the subscribed ones
first. It is today's "Following", renamed in the interface — the account's link and ⌘K
say Subscriptions too, and a switch says Subscribe and Subscribed. The profile's own panel
of the same rows gave way to one line linking to this tab (2026-10-09): one list of
subscriptions, and unsubscribing is its switch there. Nothing about what can be
subscribed to changes here: channels, podcasts and news topics with a monthly cap are the
subscriptions slice, after playlists. The drawn
definition of a targum left this page the same day (the FirstRun boards draw none); the
arrival's welcome says what targum is. *(Reversed 2026-11-03, "A targum is said once".)*


### The finished box is three figures — 2026-09-25

David, looking at the ink block a finished section inverts to: "let's review what info we
give at the end of each lesson". It held a sentence ("You finished a targum."), an ordinal
and a date ("Your 1st · Sep 25"), the ledger's increment as delta and standing for known
and saved ("12 newly known · 2800 known"), a reading-day or longest-run line, and three
lines of words — looked up here and how often before, read here without a look-up, and an
offer to keep two or three. Each was argued for on its day (#173–#175). Together they were
a paragraph to read at the moment a reader wants to move on. Asked, David chose: "literally
just a count, more mathematical, statistical, quick to scan"; this text only; lead with
the win "but keep it very clear — just scan with eyes and get the info"; and four equal
tiles over a single big number.

- **One line and three tiles.** "Finished · #14" on the first line, Undo on the same
  line. Under it three figures of equal weight, each with a two- or three-word label under
  it: **+N words known** (what became known while this section was read, the words the
  press marked included), **N% known here** (the header's own figure, taken after the
  press), and **N words looked up** (distinct words tapped for a meaning here). Serif
  tabular figures on the ink, as the ledger's figures always were.
- **A zero is shown as 0**, never hidden, so the three always stand in the same places and
  a reader learns where to look. "Lead with the win" is kept by the figures being wins or
  plain facts — nothing in the box is a verdict — and when nothing was won the count leads:
  finishing is the win.
- **This text only.** Standings — 2800 known, 140 saved, the longest run — live on Your
  Progress, which is where a reader goes to see a standing. A delta beside a standing is
  two numbers to reconcile; a delta alone is one to read.
- **Dropped:** the date (Your Progress keeps it), the sentence (the line says "Finished"),
  the saved count, the reading-day and longest-run line, and the three lines of words.
  The longest run is now said only on Your Progress, which amends 2026-09-03's "announced
  only in the delivered increment". The words a reader looked up are still counted, still
  kept under `targum:cards:<language>`, and still what Words draws from; they are no longer
  listed here.
- **A percentage is allowed here**, which amends #174's "never print a percentage": the
  figure is the header's "N% known here", already on screen, counted from real marks, and
  it is about the text, not a grade of the reader. "Score", "points" and "level" stay
  banned, and nothing on the block moves.
- **In a playlist it is said twice, briefly.** The line the reader lands on says the same
  three after the title: "Finished <title> · +12 known · 96% · 3 looked up · Undo". And the
  playlist's end card adds them up across the texts finished in it: texts finished, +N
  words known, the share known across all of them weighted by words, and words looked up,
  in the same tiles.

What it does not overturn: a section is finished once, the press is the reader's, Undo
takes back the finish and the words, and the increment is still drawn only where the
section is finished in place.


### The foot is one block — 2026-09-25

*The press no longer marks anything; marking the rest is a separate press under it since
2026-10-13 ("Done marks nothing; knowing them all is a choice", at the head of this section).*

David, on a phone at the end of the second text of a playlist: "This positioning of buttons
at end of Playlist lesson does not feel intuitive to me." The foot of a section was three
things written on three different days: the playlist's line with Back and a teal Next
(#366), a strip offering the words never marked (the first alpha reader), and a leaf Done
that finishes the section (#173). They stacked in the order the code happened to append
them, so moving on came first and finishing came last, with two primary colours a screen
apart and a gap the player's margin opened between them. And Next finished nothing: a
reader who went Next, Next, Next through a set had finished nothing on Your Progress.
Asked, David chose each of the following; outside a playlist, "I never liked the two
button positioning (done + mark words) find a sleeker design for it".

- **One block at the foot, in reading order:** where you are, one press, one quiet way to
  press it differently, and what comes next. One primary colour, §13's pill.
- **The press says both halves.** "Done, and mark 12 words known" finishes the section and
  marks the words never marked, in one press; "Done without marking" under it, as a text
  link, finishes it alone. With nothing left to mark the button is "Done" and there is no
  link. Names and numbers are still cleared by the press and still never called words.
  "Offered, never done for you" stands: the press is the reader's, and it says what it
  does before it is pressed.
- **In a playlist the press is Next.** "Next, and mark 12 words known" / "Next" / "Next
  without marking", and on the last item "Finish" in the same three forms, followed by the
  end card. **Moving on finishes the section**, which amends #173's one Done per section:
  a section is still finished once however often it is pressed, but leaving forward is the
  press. A swipe forward, the arrow and the Next among a video's keys finish too, without
  marking: a swipe is a press (2026-09-23), and marking words is never done by a gesture.
- **Back is a small link on the line that says where you are**: "← Back · Couples and
  everyday life, 2 of 3". "Up next: <title>" is a small line under the press, not a second
  button naming the same place.
- **Undo is where the reader lands.** A press that leaves the page takes the reader to the
  next item, so the next page says, once and briefly, at its top: "Finished <title> · 12
  words marked known · Undo". Undo there takes back both, the finish and the words. Coming
  back to a finished section still offers Undo on its ink block, as it always did.
- **The ledger's increment is not drawn when a press leaves the page.** It is drawn at the
  foot of a section finished in place, as before (2026-09-03); a reader who has pressed
  Next is already reading the next thing, and the counts are on Your Progress.

What it amends: the separate Done at every section's foot (#173) and the separate offer
under the text become the one press. "Up next" shown only once finished (#173) stands
outside a playlist, where the door to the next section still appears after the press. What
it does not overturn: a section is finished once however often it is pressed, the finish
travels to the account, and the words a press marks are one Undo away.


### Yours and everyone's — 2026-09-25

David, on a phone, reading "It's on your texts too" under a build: *"there is some
redundancy with Library and with the Your uploads tab within that. Further, I don't know
if the user will understand intuitively the difference between library and texts."*

He was right on both counts, and §12 was the cause. "A build is on the shelf while it is
building" (2026-09-17) called the Library "the one page that can honestly say
'everything of yours is here'", and put a build under Your uploads. "The shelf says what
a text is at a glance" (2026-09-24) made Your targums a place in the nav, "where a reader
goes back to what they started". Both were true, so both pages listed an upload, drawn
two different ways, and one place went by three names: Your targums at a desk, Texts on a
phone, Your texts on Learn. And the wait page sent a reader to Texts to find a build that
was only in Your uploads.

- **Your targums is yours; the Library is everyone's.** Your targums holds everything of
  yours: what you built from the library, what you brought, what is being built right
  now, and the trash. The Library holds the texts targum offers everybody, and nothing
  else. **Your uploads is gone as a tab.** The Library's tabs are All texts, and the Beit
  Midrash for Hebrew.
- **A text you built from the Library is still marked in the Library.** Its row says so
  and opens your copy. That is the catalogue telling you which of its books you already
  have, not a second shelf.
- **A build is a row at the top of Your targums from the moment it starts**, with its
  title and how far it has got, and becomes the ordinary row when it is done. This
  replaces the same rule's home under Your uploads. The wait page, Add and the Library's
  own row still narrate it where the reader pressed.
- **One name: Your targums.** At a desk it is "Your targums"; on a phone and in a
  narrow window "Your" drops, as it does for Progress, and it is "targums". This
  retires "Texts": the 2026-09-24 worry that "targums" alone read as a typo is outweighed
  by a place with two names. Learn's cards and ⌘K say Your targums too.
- **The shared shelf stays in the Library.** The texts targum builds for everybody are
  targum's until you open one. Once this browser has opened one, it is on Your targums
  beside your own, with nothing on it to delete, because it is not yours to delete.

What it does not overturn: one row per text in each list; a build narrated where it was
pressed; the Library's filters and its band, which are for choosing and now have only
choosing to do.


### The grant is one press, and chatting is included — 2026-09-24

A design and QA pass over the connector and playlists found that the approval page and the
words around it had drifted apart. "A scope is a press that lasts" (2026-09-22) says the
press is the reader *ticking* the spending scope. The page never drew a tick: it grants
what the app asked for, in one press. Meanwhile /connect told strangers to "Tick what you
want", and every tab's steps said "choose what it can see". David, asked which one should
give way: **keep the one press.**

- **The approval page grants the scopes the app asked for, all together, in one press**,
  and says plainly what each one lets the app do. Connect and Not now are the only choices.
  To change what an app may do, you disconnect it from your account and connect it again.
  *(Amended 2026-11-14: connecting again is enough, because it revokes the older grant;
  see "Connecting an app again replaces its older grant, and a grant left alone ends".)*
  Nothing on /connect, in the FAQ or in the steps promises a tick.
- **Chatting is included.** A message rounds to zero credits ("A cost is credits",
  2026-09-23), so the reader is told it is included rather than "a few seconds of your
  credits". Credits are named only where audio or video is, with the rate beside the balance.
- **A Russian reader is promised Russian.** The Russian /connect says a Russian line
  under the Hebrew and asking in Russian, because the contract writes `= ` lines in the
  language the reader reads.

What it does not overturn: the spending scope is still the consent, the two ceilings still
hold, and the model still cannot press anything. The consent just covers the whole request
the app made, not a subset the reader picks, and the page has always done exactly that.


### The shelf says what a text is at a glance, and has its own door — 2026-09-24

David, looking at the shelf: it should tell the reader, without opening anything, the
text's name, how long it is to read or to watch, its level, when they added it, how much
of it they know, whether they have read it, and which playlists it is in, with a picture
where there is one. "Also we need an easier way for the user to quickly navigate to their
shelf." The shelf was reachable only from Learn's "All your targums", hidden when Learn had
no cards, and from ⌘K.

- **The nav is five: Learn · Your targums · Library · Your Progress · Add.** This amends
  "Add is a place again" (2026-09-13), which made it four. The shelf goes second because
  it is the second most visited: it is where a reader goes back to what they started. On a
  phone "Your" drops, as it does for Progress, and the bar takes five columns.
- **A row carries seven facts, in this order:** the picture; the title with its English
  under it; one line of facts (length, level, known share, and when it was added for an
  upload or last opened for a library text); its status; and, on the right, Add to
  playlist and a ⋯ for the rest (chapters, delete). The playlists a text is in are named
  on the fact line. On a phone the fact line wraps under the title, and status and
  playlists fold into it.
- **Length is what the text takes:** minutes to read, or the recording's own length for a
  video or a recording ("4 min video"), read from the manifest.
- **A text has a level, and it is the text's, never the reader's.** *(No longer said on the
  row since 2026-10-09 — §12, "A text is named in everyday words": the rung is measured and
  sorts, and the fact line drops it.)* It is the ulpan rung,
  with CEFR beside it, whose vocabulary covers 90% of the text's running words, measured
  from word frequency (95%, the research's unassisted threshold, until 2026-09-27: see
  the entry of that date). It is not the tier count the library's Easier/Harder chips use. "Never tell the reader they are at a level" stands:
  the label says what the text needs, not where the reader is. A band is still not a CEFR
  level; a whole text's coverage is.
- **Known share is a percentage on the shelf**, as it already is on the library's cards
  ("You know 72%"). The count in ten stays on the press card, where it came from.
  *(Superseded 2026-10-29: the press card says an exact percentage too.)*
- **Status is three words:** New, a part count while reading ("3 of 6"), and Finished,
  with the leaf check that "Recently read" already uses.
- **A video import gets a picture:** one frame from its own cut, kept beside the reader
  and served like a cover. The letter tile stays for a text with no picture.

What it does not overturn: one row per text in one list; covers as the library draws
them; no counts of things watched; no level on the reader.

### The connector is a banner and a line in the foot — 2026-09-24

**This retires "A door that is not a text — 2026-09-22"**, below, which put targum in Claude
and ChatGPT into Learn's row of doors, styled exactly like the reading doors. It shipped,
David looked at it on the live page, and said: *"advertise the mcp in some other way, maybe
a separate button or a banner"* — and, asked where, *"Banner and it should be in footer"*.

The objection was written down the day the decision was taken, under Risks: *"a third door
where two carry texts. Learn's first job is getting somebody into something to read, and a
door styled identically but carrying a way in instead competes with the two that carry
one."* It was right, and what settled it was looking at the page.

- **A banner, above the row.** It announces something once, where a door goes on asking for
  ever. It is not in the row, so the row is things that carry texts again.
- **A line in the foot**, which is the permanent home: the foot is already where the things
  that are always true and rarely wanted live, and this is one of them.
- **It goes when it has been taken up.** Not a dismissal anybody has to remember — the
  banner is drawn only for a reader with no connection, which the account already knows. A
  reader who has connected is never asked again, on any device, with nothing stored to make
  that so. The cross is for somebody who does not want it *now*, and that one is
  per-browser, because it is a convenience and not a fact.

**And the doors are counted, which they never were.** The 2026-09-22 entry asked for "a look
at whether the reading doors' press rate moves after it ships". That look was impossible:
`learn.html.j2` never loaded `events.js`, so no door on this page has ever been counted and
the question could not be answered even in principle. It is wired now — the reading doors
and the banner alike, as `control` events, which carry a name and a window width and nothing
else. So this change is measurable and the one it replaces was not.

What it does not overturn: the row still decides on the reading doors alone whether it is
worth drawing at all; nothing on Learn pushes; and §6 still governs the words, so the banner
says what a reader gets rather than selling it.


### Asking to practise a language is how you choose it — 2026-09-23

David, in Claude, on the day the connector went live: *"Bonjour, je veux pratiquer mon
français. Est-ce que je peux faire ça avec Targum?"* — and was told no, because his targum
account was configured for Hebrew only. Two tools carried the same guard, `how_to_talk` and
`record_turn`: a language not in `Store.learning` was refused by name.

**The guard had it backwards.** Saying, in your own words, that you would like to practise
French *is* the reader telling targum what they are learning — a plainer statement than the
picker, because nobody opens a picker by accident. Answering it with the account's own
configuration makes the product argue with its reader about what the reader wants, and
points them at a page they are not looking at.

So the guard is gone from both, and the answer splits along the seam that already exists:

- **Talking is free and writes nothing.** `how_to_talk` hands over the contract for any
  language in `TALKED`, whatever the reader has chosen. The ledger comes back empty in a
  language they have no words in yet, which is true and is the point — there is nothing
  there to protect, because nothing is spent and nothing is kept.
- **The language goes on where something is already being written.** `record_turn` keeps
  the first line the reader writes and turns the language on in the same breath. That is
  the first moment anything of theirs is recorded, and it happens under `chat` — the one
  scope whose words on the approval page say it keeps what they write. That scope now says
  so out loud, and dropped the word "Hebrew" while it was there, which had stopped being
  true the moment French could be spoken.

What is still refused, and by a better test: a language targum cannot hold a conversation
in. Aramaic has no contract (#284), and the refusal names that rather than the account.

**`Store.also_learning` adds; it never replaces.** `choose()` writes a kind wholesale,
which is what a form submitting a set wants and the wrong shape here — a reader asking for
French has said nothing about Hebrew. There is a trap underneath it that a test found
rather than a reviewer: `_chosen` answers a person with *no* rows with the default,
`{"he"}`, which is almost everybody, because almost nobody opens the picker. Inserting one
French row beside that turns an implied Hebrew into an explicit French and drops Hebrew on
the way, silently. So the effective set is written down whole, the first time anything is
added to it.

What it does not overturn: ownership comes from `Ctx` and never from an argument; a build
still needs its own press; `REQUIRED_LEARNING` still keeps Hebrew on; and the model still
decides nothing — it passes on a line the reader wrote, and the reader wrote it.


### A playlist is swiped, and one press takes the set — 2026-09-23

David, the same day, after a connector found him twelve Hebrew reels and could not bring
them in: "Once in a playlist they can simply swipe into the next targum super fast, giving
almost an instagram like feel to it. They won't really even feel like they are learning."
For YouTube, articles, anything. The first stranger session (2026-09-03) said the product
feels like work; this is the answer to that from the other side — not less machinery, but
the machinery arriving one item after another without a decision in between.

It reverses two written rules and adds a thing a reader owns. Each is said here before any
of it is built.

- **A playlist is the reader's.** An ordered list of texts, kept on the account and not
  in the browser, with a name. Four hands make one: the connector, targum's own chat, the
  reader by hand (add to a playlist from any reader or shelf row), and targum, whose own
  sets — "couples and everyday life", "in the kitchen" — are built once on the shared
  shelf like the Khan Academy rows and cost the reader nothing to open. A playlist of texts
  already on the reader's shelf costs nothing either. This is not `series.py`: a series
  comes out on its own clock, and a playlist is a list somebody made.

- **One press takes a named set.** `video/youtube.py` refuses a playlist address with "A
  playlist is a queue of separate decisions", and until today every build was a quote and
  a press. A set now quotes as one: each item named, each with its length and how much of
  it the reader knows, the total in credits, and one press on targum's page that builds
  them all. That is still the reader's own hand on targum — "A scope is a press that
  lasts" (2026-09-22) is the precedent for a press that covers more than one job, and
  this one covers a list the reader can read before they press. What does **not** change
  is the harvest guard: a playlist, channel or feed *address* is still refused, because
  an address names somebody else's list, and the set is a list the reader (or a model on
  their behalf) wrote out item by item. *(Amended 2026-10-09: a channel or a podcast's
  feed is accepted as a subscription, going forward only and an item at a time — see "A
  channel or a podcast is subscribed to, never built from its address". Every other door
  still refuses it.)* Every item is still their private import and
  never the catalogue (#126). A set is capped, at twenty to start — the number is the
  build's to tune, the cap is not. *(Amended 2026-11-07: a course's own playlist holds
  the whole course, up to 200 — see "A course's playlist holds the whole course". Every
  other set keeps twenty.)*

- **A swipe is a press.** "Nothing plays until pressed. Autoplay is the arcade's move"
  ("A text that carries media opens as its media", 2026-09-03) was written for a page
  that starts itself. Inside a playlist the reader's swipe
  is their hand choosing the next one, and the next one plays. Nothing plays on arrival
  — not from a link, not from the bell, not when a playlist is opened; the first item
  waits for its press like any text. A swipe back plays nothing new.

- **Inside a playlist, a video opens watching.** "A video text opens as its transcript"
  (2026-09-17) stands for a text opened on its own, where the reader came to read. A
  reader who swiped into a reel came to watch, so there it opens as the picture with its
  line on, the way a reel is watched, and one press puts it back to reading. An article
  opens as its text; the next item is past its end, so a long text is read before it is
  left, and a swipe mid-text scrolls the text.

- **The end offers more, once.** The last swipe lands on a card: the words met across the
  set, and one next set chosen for them, quoted like any set and built only on a press.
  It never refills itself. A feed that tops itself up is the Instagram habit that turns
  "does not feel like learning" into "does not feel like anything", and a quote that
  spends is not a thing that happens because a reader kept swiping.

- **Motion stays optional.** The swipe is a gesture, not an animation: under
  `prefers-reduced-motion` the next item replaces this one with no travel. And every swipe
  has a key — a visible Next and the arrow keys — because a gesture nobody can find is a
  control without a job.

What it does not overturn: a quote is information and the model cannot press it; nothing
that spends happens on a model's decision; engagement yes, arcade no — no counts of reels
watched, no streak for swiping, and the words met are the only number at the end.

**Amended 2026-09-25: a text joins a playlist whether or not it is made.** David asked
Claude, over the connector, to add a weather forecast to the news playlist it had just
quoted. The model could not: `add_to_playlist` took only texts already on the shelf, so
it quoted the forecast alone and offered to add it "once it's on your shelf" — a second
press, a second page, and a promise the model had to remember to keep. Now
`add_to_playlist` takes a link or a library id too. The text is quoted the way an item of
a set is, and its job joins the named playlist unclaimed. The press is still the set's
page, `/set/<id>`, and it claims only what is still waiting, so a text already made or
already being made is not charged again. Nothing here spends on the model's word: adding
is a quote, and the reader's press is the only claim.

### The connector talks by the contract — 2026-09-23

The connector shipped with one sentence for the host at `initialize`, and it said what the
tools were and nothing about how to talk. So a reader who asked Claude for something to
read in Hebrew was answered in English, about Hebrew: the conversation that targum's own
chat holds in Hebrew, graded to the reader's own words, did not exist on the one surface
where somebody else's model writes the replies. David asked for it on 2026-09-23 — "it's
about immersion".

**One contract, both surfaces, now in the other direction too.** `how_to_talk` hands the
host the contract targum's chat is given (`contract_for`) and the reader's ledger block
(`ledger_block`), free and read-only, and `mcp_http.INSTRUCTIONS` and the `talk` prompt
send the host to it. It is marked `Tool.elsewhere` and never offered to targum's own
chat, which holds that contract already.

**The contract is the library's; the words are the record's.** `how_to_talk` is offered
on the `library` scope, so every connected reader is talked to in Hebrew. The ledger rides
with it only where `record` was granted (`Ctx.sees_record`), and without it the
conversation is graded to the commonest words instead of the reader's own — the words and
the slips are what `record` says it shares, and a tool that carried them past the scope
would make the approval page a lie.

Three things differ, and only three, because the host writes the replies and there is no
page of ours to draw them. Since 2026-10-06 the contract a host is handed says them in
its own sentences (`hebrew.for_connector`) rather than in a note above it that overrode
one, which a host was seen to ignore; targum's own chat is handed `contract_for` as it was:

- **The translation is asked for, not shown.** On targum's page every `= ` line is
  folded and a tap opens it. A host cannot fold, so an unfolded line under every Hebrew
  line would be the in-app conversation with its folding taken away, and the reader
  would read the English. The tap here is the reader asking: the `= ` line is written
  for the lines they ask about, or for all of them once they ask for that. A new word
  still gets its meaning, once, after the reply.
- **The recast is targum's.** Where the scope that spends is granted, every line the reader
  writes in the language goes through `record_turn` before the host answers, and the
  recast it returns is the `> ` line — the host's own correction is never shown as the
  record's, which is §12's "The host's correction is never the record" read from the
  page's side.
- **A door is a link.**

What it does not overturn: never a level; the length; the vocabulary; the host is still a
host, and a host that ignores the instruction is not something targum can stop. The
contract is the best a server can do, and the in-app chat stays the one place it is
guaranteed.

### A cost is credits, and a credit is a minute — 2026-09-23

Two entries below say a cost is hours. "Price language left the product the same day — the
reader pays by the month, so a wait is a time and a cost is hours" (2026-09-13), and "hours
said in hours and never in money" (2026-09-22). **Both are retired here.** What replaces
them: **a balance is credits, and one credit is one minute of audio or video.**

The hours language broke in two ways, and only the first is a bug.

The first is grammatical. "Hours" was doing duty as the pool's name *and* as a unit, so any
cost under an hour put the two in one sentence. The press card for a one-minute video read
**"Uses 1 minutes of your hours"** — a plural error and a category error in six words, which
is what prompted this. That alone would argue for saying minutes, not for a new noun.

The second is what actually kills it. Hours described the pool truthfully while the pool was
only audio: a recording transcribed on the way in, speech synthesised on the way out, both
things this product buys by the clock, and `serve.UPLOAD_SECONDS` sums them in seconds. Then
a written line of Hebrew began drawing on the same sum — charged, through
`hebrew.seconds_for`, as the time it would take to say aloud. That conversion is defensible
and it is invisible, and a reader told that writing a sentence costs them hours has been
handed a rule they were never given. The pool stopped being hours before the word did.

**Credits, and not minutes, and the argument against was heard.** A credit is a minute, so
the name carries no information a minute did not: "1 credit" must be taught where "1 minute"
is already known. It is taken anyway, for one reason — a credit is a quantity the reader
*holds*, and a minute is a duration a thing *has*. The pool is no longer a pile of durations,
and the moment anything is priced that has no length, "minutes" fails exactly the way "hours"
just did, while "credits" does not. The rate is the promise, not the unit:

> 480 credits a month — 8 hours of audio or video.

**The rate is shown wherever a balance is, never only on the pricing page.** A credit that
has to be converted from memory is the invented currency §6 forbids; a credit with its
equivalence beside it is a minute with a better name. So the account page says *412 credits
left this month — about 6 h 50 m of audio*, and the pricing page says both numbers in one
line. Cost points may say the credit figure alone, because the balance they sit beside
carries the rate.

**A chat message rounds to nothing, and that is the honest answer rather than an oversight.**
Eight words is about five seconds, which is under a tenth of a credit, and rounding it up to
one would overcharge by twelve times for the privilege of showing a number. So chatting
shows no per-message cost and the copy says it plainly: chatting is included. It is still
metered — `Library.claim_turn` passes the same seconds into the same monthly sum, so somebody
who talks for hours genuinely spends them — and the daily rail stays what its own comment
already calls it, a rate limit and not a ration. Metered, and free at the scale of a message:
both true, and the page says the second.

**The word is chat.** "Checking your Hebrew" was the scope name `check` leaking out of
`oauth.py` into the reader's copy. What the reader is doing in Claude or ChatGPT is having a
conversation, the in-app surface has always been called the chat, and the rail is already
`kind="chat"`. The scope is renamed with the copy; one word in the product, the record and
the rails.

Nothing in the rails moves. `UPLOAD_SECONDS` is still the ceiling, still in seconds, still
8 × 60 × 60; 480 credits is that number divided by sixty. This is a vocabulary, and a
vocabulary change that altered what anybody is charged would be a second decision wearing
the first one's clothes.

What it does not overturn: §6's ban on invented currency, which is about **engagement** and
still forbids XP, points and levels outright — a credit is what a subscription buys, not a
score, and nothing may be earned, awarded or levelled up; there is still no money anywhere
inside the product, and the reader still pays by the month; a wait is still a time, in
minutes, because a wait is not a cost; and the reader is still never charged for a turn
targum did not buy.

### A language talks once it has a number — 2026-09-23

French, Russian and Yiddish were given talk contracts on 2026-09-22 and all three went
into `hebrew.TALKED` together, on the decision that one contract serves both surfaces:
a contract that applied on the connector but not in targum's own chat would be two
standards wearing one name. That stands, and this does not reverse it.

What it adds is the thing that decision left unsaid. `TALKED` is read by
`session.mode_for` and no flag touches it, so a language put there converses in the
ordinary product on the next deploy — not only through the connector, which is
flag-held. A language arriving in that set is therefore a release, and it should carry
what a release carries.

The three were measured the next day, 200 sentences each against a professional
translator's rendering. French scored 41.5% and Russian 35.0%, against the Hebrew
contract's 9.0% on the same corpus and the same judge. Yiddish returned no recast line
at all about a third of the time, where the other two returned one every time, and the
rule that closes its contract tells the model to prefer common words from a list that
does not exist, because wordfreq has none for Yiddish. It has no judge number.

So Yiddish came out again, into `hebrew.HELD`: written, kept, and not spoken. The
contract is good — it writes real YIVO, pointed, and refuses daytshmerish, which is the
hard part of Yiddish and the part a model gets wrong by default. What it has not shown
is that it answers every time, and a conversation that fails a third of the time is
worse for a learner than one that was never offered.

The rule this leaves: **a language enters `TALKED` when it has a number, and the number
is what the reader will actually meet.** A contract may sit in `HELD` indefinitely
without costing anybody anything; a contract in `TALKED` is something a reader is
handed. `CONTRACTS` may therefore hold a language `TALKED` does not, and never the
reverse — a conversation with no rules is the failure that ordering prevents.

What it does not overturn: one contract, both surfaces; Aramaic stays out on its own
grounds, which are a decision about the register and not a measurement (#284).

### A scope is a press that lasts — 2026-09-22

Until now the rule was absolute and written in two places: a chat tool never spends, and
the press that starts a build stays on the page where the card is. `connector.py` says why
— "a client whose consent UI targum does not control would otherwise be a way round
`Library.claim`" — and CLAUDE.md says the same thing from the other side. `Tool.spends` and
`Tool.needs_consent` were drawn on 2026-09-05 for a surface where that might stop holding,
and never set.

The surface arrived. targum reached through Claude or ChatGPT (targum-internal#80) is worth
building because the record fills there too, and the record only fills if something recasts
what the reader wrote — `slip` is written by a model's judgement or it is not written at
all. A connector that cannot spend cannot check a line, and a connector that cannot check a
line is a read-only window onto a moat it does not deepen.

So **one tool spends, and the consent is granted once rather than pressed each time.**
`record_turn` takes what the reader wrote, targum recasts it on its own model against its
own contract, and the row is written. The press is the reader ticking the `check` scope on
targum's own approval page, where what it costs is said in hours before anything is
granted, and where it is revoked. *(Amended 2026-09-24: there is no tick. The press
grants what the app asked for, in one go, and chatting is said to be included — see "The
grant is one press, and chatting is included".)* *(Amended 2026-11-14: it
lasts while the app uses it. A refresh token idle for 90 days expires, and approving an
app again revokes the older grant; see "Connecting an app again replaces its older
grant, and a grant left alone ends".)*

What makes that safe is not the grant. It is the two ceilings it sits inside — the reader's
own `CHAT_BUDGET` and the eight hours, both unchanged, both already refusing in words — and
a rate limit per token. Build them with the tool, not after it.

- **Only a line in a language the reader is learning is recast**, so a question asked in
  English spends nothing. The turn is a `job` row of kind `chat` through
  `Library.claim_turn`, on the same rails and the same `SUM(length)`. No second counter.
  In front of the claim sits a rail that can only say no (`chat/rail.py`, 2026-10-02,
  targum-internal#324): a line carrying the contract's marks, a link, code or a menu,
  mostly another script or another language, or one word said over and over is not the
  reader's own, and nothing is claimed. A fault in it is a no.
- **The host's correction is never the record.** It writes what the reader wrote; targum
  judges it. One table, one judge, one standard — which is the whole reason the re-check is
  worth paying for rather than trusting what comes back.
- **A build still needs its own press.** Nothing here touches that seam: a quote over MCP
  is still information, and it now carries a link to a targum page with the button on it.
  The model still cannot press anything, anywhere.
- **Elicitation is refused.** The protocol can ask the reader a question mid-tool-call,
  which looks like the missing consent surface. It is the host's UI, and a host that
  implements it badly would be deciding whether money moves. Consent is targum's page.

What it does not overturn: ownership comes from `Ctx` and never from an argument; no
invented currency; hours said in hours and never in money; the reader is never charged for
a turn targum did not buy. *("Hours said in hours" was retired on 2026-09-23 — a cost is
credits, and a credit is a minute. The rest of this line stands, and so does the scope
being renamed from `check` to `chat` by that entry.)*

### A door that is not a text — 2026-09-22

*Retired 2026-09-24 — see "The connector is a banner and a line in the foot" above. The
door came out of the row; the reasoning below is kept because the alternatives it weighed
are the ones the replacement had to answer.*

Learn's row of doors has been two since 2026-09-06, and they are registers: Modern and
Biblical, each carrying its own next text, its own progress and its own share of words
known. The code says what the row means — "the track is the register, never a level" — and
everything in it has so far been something to read.

It now holds a third that carries a way in instead: **targum in Claude and ChatGPT**,
styled exactly like the other two. Note 19 of 2026-09-22 asked for the invitation to be
prominent on Learn, and the alternatives were both worse — a dismissible card on a page
whose own panel promises "still pull and never push", or the account page, where nobody
finds a feature.

Styled the same is the decision and not an oversight. A door drawn as a lesser thing reads
as an advertisement, which is what the page must not carry; drawn as a door it is what it
is, a way in, and the reader chooses between three doors instead of two.

**It is appended, never counted.** The row is drawn only when there are enough reading
doors to be worth one, and that rule still reads the reading doors alone. A row holding
nothing but the way into Claude would be the first thing a new reader met on a page whose
own panel promises to pull and never push — an advertisement standing where a text should
be. So it is permanent in the sense that matters, never dismissed and always there, and
it is there only where there was already a row.

It is also the one door that is a link rather than a button: it goes somewhere, where the
others swap the sheet below, and it is never marked as the way the sheet was reached
because it never is.

The cost is real and is written down here so it is not rediscovered: Learn's first job is
getting somebody into a text, and a third door competes with the two that carry one. The
only signal that would say so is whether the reading doors are pressed less after it ships,
and the `event` rows are where to look.

### The arrival asks which language first — 2026-09-20

"How in on-boarding does the russian user switch to russian?" David asked, and the honest
answer was that they did not. An account's `reads` decides two things — the language of
the line under each Hebrew one, and the language the desk speaks (§13) — and a new account
was English in both. The ways out were the profile page, a question the conversation asks
once and only of a browser that already says Russian, and the operator marking an invited
address beforehand. The front door had a switcher, and what was pressed there was dropped
at the next link: the sign-in page went back to the browser's language, and the phone of
an olah who reads Russian is as often set to Hebrew or English.

So the arrival is **three questions, a screen each**, and the first is *What is your
native language?* — David's wording, the same day, over "Which language do you read?": it
is the question a person answers without thinking, where the other asks them to work out
what targum means by reading. What it sets is unchanged — `reads`, so the line under the
Hebrew and the desk. A reader whose native language is neither has a third row, **Other ·
Другой**, in both languages because it is nobody's own name: it sets English, the only
other language there is to read into, and it is an answer, so they are not asked again —
Skip says "not now", and this reader means "neither". This amends "The arrival is two questions" below in its count and in nothing
else: one question a screen, where it is said in words, a Skip on each, a Back on all but
the first, and the last answer opens the text.

- **First, because it is the one that cannot wait.** A reader who cannot read "What are
  you interested in?" cannot be asked it.
- **Asked in every language it offers at once.** The question a line a language, each row
  in its own name — English, Русский — and each marked as what it is. It is the one screen
  that may not assume the page's language, so its words are in `learn.js` and not in the
  catalogue. No flags: §10 stands, and the language menu's exception is the menu's.
- **Pressing a row is the answer**, as on the ladder. The account is told the way the
  profile page tells it, and the page is loaded again where the answer changed the
  language it should be in, because the server draws a desk page in one language. It
  comes back on "2 of 3", with the language one Back away.
- **Asked of everybody who has never said, and of nobody who has.** Not only of a browser
  that says Russian: that is the wrong signal for exactly the reader this is for. An
  account with `reading` rows has said — its own, or the operator's mark; so has a page
  that arrived in another language, a browser that holds a choice, and a reader the
  conversation asked. `first.js` and the arrival keep the same two keys, so neither asks
  after the other. `/account/me` says `readsSaid`, because `reads` answers English for an
  account that has said nothing and the two have to be told apart.
- **A press on the front door is a press.** The switcher's choice rides the sign-in link,
  the sign-in page and its email are in it, `signin.js` keeps it as what the browser reads
  into, and Learn hands it to the new account — once, at the arrival, which is the one
  moment it is certainly a new reader's. Only what was pressed is carried; a language the
  browser merely suggested is used and not kept.
- **The first text is one with their language under it, where there is one.** The shelf is
  English throughout and Russian in places (beta), so the arrival looks across all three
  subjects for a text whose `targets` has the reader's language before it makes its
  ordinary pick. Where none has it, the ordinary pick, in the language it exists in: a
  Russian desk over English lines, which is the true state of the shelf and the argument
  for translating more of it. Nothing is translated on the way in — no spend on a press
  that did not ask for one.

`test_learn_arrival_language.py` holds the rules; `test_pages_browser.py`'s arrival answers
the language first, and its walk into a text is six presses where it was five.

### A reel at the size a reel is — 2026-09-20

A design review of the arrival, the vertical film and Learn, at 320 to 1920 wide. Most of
what it changed is a repair and needs no entry. Three things are decisions, and would be
"corrected" back by somebody reading the older entries.

- **The fixture films were too small to fail.** `tiny.webm` is 64x36 and `tall.webm`
  36x64. Watching is a grid, a grid track left `auto` is sized by what is in it, and a
  reel comes down 480x854: the picture made its own row 2562px tall on a 900px window,
  with the line and the transport under the fold, and a landscape film did the same in
  any window shorter than it. Every test of the mode passed. `reel.webm` and `film.webm`
  are the sizes the importer keeps, and `test_reel_browser.py` lays them out at six
  windows. A layout test wants a fixture the size of the thing.
- **An upright film in a wide window has its line beside it, not over it.** "Laid over
  the picture in landscape" (2026-09-03) is right for a film that fills the window. An
  upright one is a column in the middle with a letterbox each side wider than itself,
  and the line and the transport were both laid across that column: two thirds of the
  picture on a phone turned sideways, and at any size the place a reel burns its own
  captions in. So: the film at the start, the line next to it as text on the letterbox,
  the transport under the line, and the tap that plays the size of the picture. Portrait
  is as it was — picture, line, transport, down the window.
- **A docked reel on a phone is an occupant of the band**, full width like any other,
  the picture in the middle of it and its keys down the edge. It was an 11rem box in the
  corner with the page showing beside it, and in a Hebrew text the corner it took is
  where every line begins. At a desk the upright dock is 13.5rem, as wide as its keys
  need, and the grip drops its word there and nowhere else (2026-09-14, "The picture's
  keys say what they do", stands for the other three).

And on the arrival, inside what 2026-09-19 settled: the question is set as a card title
at a desk as it already was on a phone — it was the size of the hint under it — and at
48rem the ladder is two columns of four, read down then across, because eight rows put
the text "somebody who ignores it still has" under the fold at 1440x900. Not now, on the
words-you-know panel, stands at the panel's head rather than under its fifty rows.

Three more the same day, each asked for by David after the review named it.

- **The build measures a film, so the page need not wait for it.** The shape came from
  the film's own metadata (2026-09-17), which is right and late: until it landed a reel
  stood in the stylesheet's 16/9 and then jumped upright. `tools.frame` reads the cut's
  size, `ManifestPart.frame` keeps it, and the page carries it as `tall` in the panel's
  class and `data-film` beside it. An attribute and not a `style`, because a served
  page's policy allows no inline style. A manifest from before today has no measure, so
  the render asks the cut on the disk, and a reader rendered again is put right without
  being imported again. The film still has the last word when it arrives.
- **The second question has a Back.** "One question a screen" stands, and so do Skip
  and the five presses. But the arrival went one way only, and a reader who pressed
  Next a subject early could not see what they had chosen. Back is a ghost beside Skip
  on the second screen and nowhere else; the subjects are as they were left, and Next
  keeps them again if they change.
- **Mark known, and None.** The two presses under the words-you-know list said "Mark
  checked as known" and "None of these", which §6 already called long ("a button or a
  link is one or two words"). On a phone they would not share a row beside the pill, so
  the strip stood two rows tall over a list with three rows showing at 320x568.

### The arrival is two questions, a screen each, and the second one is kept — 2026-09-19

The arrival is the one thing a new reader is asked, and until today nothing about it was
written here. It was built under targum-internal#294 and argued over under #306, and the
whole of that lived in commit messages and comments in `learn.js`. It goes here now
because it ends in a departure from a rule this document states twice.

**What is asked.** *What are you interested in?* — nineteen subjects in the words a person
uses about themselves, three at least, every one offered whether or not the shelf can
answer it yet, because three answers are a profile and a profile may name what has not
been filed (#294, 2026-09-17). Then *How much Hebrew do you have?* — the eight rungs of
the ulpan ladder `level.py` climbs, said as what a person can **follow** rather than what
they can read ("I follow slow Hebrew, with help"), because many come to listen and to
watch (#337), with the kitah letter as the smaller half of each row.

**A level was asked, then not, then asked again, and this is the fifth state.** §6 says
engagement counts real things and never a level, §12's "A language with CEFR levels shows
them" says every level shown is *measured*, and `learn.js` has said since it was written
that nobody is asked how good they are. Against that: the measurement happens after the
first text, so the one routing decision it cannot inform is the one a reader meets first,
and a reader at gimel who is handed Scene 1 has been patronised before they have pressed
anything. #306 was closed against (2026-09-17, morning), decided narrowly for — asked,
used once to pick the first text, kept nowhere (2026-09-17) — and decided against again
the next day, because a rung asked and thrown away "stops a reader on their first visit
for an answer thrown away before the page is drawn again: the worst half of both".
David reopened it on 2026-09-19 — "I think we should ask level" — and chose the variant
the card had named and nobody had built:

- **The answer is kept**, on the account beside the subjects, so a phone's answer is not
  asked again on a laptop.
- **It is a seed.** While nothing about the reader has been measured, it decides the
  three things that otherwise have nothing to go on: which text opens first, the band
  the Library opens on, and how hard the conversation writes.
- **It is outvoted by the first measurement.** The moment the reader's own marked words
  reach a rung — by reading, or by the claim grid a minute after the first text — the
  measured rung is what everything reads, and the declared one is not consulted.
- **It is never shown back.** Your Progress shows the measured rung and only that, still
  "A guide, not a placement"; the conversation still never says a level to the reader;
  nothing anywhere says "you said gimel".

So it is a declared level, and the rule it departs from is real. What keeps the departure
small is that the number has a short life and no display: a reader who overclaims gets a
hard first text and is corrected by their own taps within minutes, and nobody downstream
inherits the error, which was the objection.

**One question a screen** (David, 2026-09-19: "one question page", "always clear what
next step is"). The subjects are a screen with a **Next** that wakes at three; the rungs
are a screen where pressing a row is the answer; each says where it is in words ("1 of
2") and each has a **Skip**, because a question a reader may not decline is a gate, and
the arrival is not one. **The last answer opens the text it chose** — the reader, not
Learn with a card to find. On a phone each step is the screen: the subjects wrap as
pills instead of standing as nineteen rows, and Next and Skip are fixed at its foot,
which is the one place a fixed control is right because there is no page under it yet.

This fixes something that was false on a phone. The arrival "sits on the desk ground
rather than in a card… somebody who ignores the question entirely still has a text open
and loses nothing" — true at a desk, where the sheet frames a reader under it, and untrue
under 40rem, where there has been no sheet since 2026-09-14. There, the only filled
button on a new reader's first screen was a disabled one.

**Learn on a phone has one lead.** The cards were "each worth pressing equally" and so
none said *start here*. The first card — Start here, or Continue — is the lead: across
the column, with the one filled button on the page (§13, "filled in the primary, one per
view") and its verb on it. The rest sit under it as they were.

`test_learn_js.py` pins the two steps, the skip, the rung kept and handed back, and the
measured rung outvoting it. targum-internal#334, #306.

### The Beit Midrash comes back, as a way of walking the one list — 2026-09-19

"It is time to build the 'Beit Midrash' section," David wrote: another tab after Your
uploads, only for Hebrew, inspired by Sefaria's navigation, so that "someone who only
studies Biblical Hebrew should be able to find what they are looking for right away."

There was one before, and it was taken out. The catalogue was two shelves with a switch
between them and two sets of addresses, and "a reader had to know which room a text was in
before they could find it, which is backwards for the one page whose whole job is finding
something." What survived was the tagging (`catalogue.Tag`, `beit_midrash()`), kept so
that the texts a reader came for could one day be shown alone. `test_pages.py` forbade
the name on the library page, and `test_hosted.py` still refuses the old addresses.

So the name returns and the shape does not. **The Beit Midrash is not a second room; it
is the one list asked a different question** — not "what is it about" but "where does it
stand". Every text in it is also a row under All texts, at the same address, drawn by
the same code; `test_library_js.py` pins that, and the old test now asserts the invariant
it was protecting rather than the absence of two words.

It lives inside the rules that were already here:

- **"The list stays one list"** (The library folds, 2026-09-01). A door narrows the list
  the way a subject does, and the search still looks behind every door at once.
- **"A collection is not a second layer and must not become one."** Behind a door the
  collections are the ones the list already folds into, drawn by the same rows and
  cards — and standing **open**, because Sefaria's shape is every book under its
  heading, and a student looking for Ruth should not have to guess which of three shut
  rows it is in. The tab, Tanakh, Ruth: two presses.
- **"A row of chips is drawn from the rows that exist"** (2026-09-17). Seven doors —
  Tanakh, the Torah by portion, the Aramaic translations, Mishnah, Halakhah, Thought and
  ethics, Liturgy —
  and not Sefaria's dozen: there is no Talmud and no Midrash on this shelf, and a door
  with nothing behind it is a dead end. Each door carries its count.
- **Hebrew's alone** (§13: what only Hebrew has hides under another language), and drawn
  only where the catalogue says which door anything stands behind (`Collection.door`).

Two things it does that the rest of the library does not, each on purpose:

- **The level band does not apply.** All texts opens on what a reader can read now. A
  tree that hid the Writings from a beginner because they are hard would be a tree with
  branches missing; the reader came to see where things stand, and each row still says
  how much of it they know. The same reasoning took the band off Your uploads *(a tab until 2026-09-25)*.
- **It crosses a language line, at one door.** The Targums are Aramaic rows and have a
  door here (David, 2026-09-19: Sefaria files Targum under Tanakh, and a Torah student
  looks for Onkelos beside the Torah). They open as Aramaic readers, their words still go
  to the Aramaic list (targum-internal#202), and the door says what they are — "Aramaic
translations" under תרגום — because the Latin word is the product's name and §2 keeps it
lowercase and for the product alone. Nowhere
  else does the Hebrew shelf show another language's rows.

The tree has an address — `#bm`, `#bm/tanakh` — the first view of this page that does,
so a link can land somebody on a door. targum-internal#68, the account preference that
shows *only* these texts, is a different thing and still unbuilt; it was renamed the same
day and will read this tab's predicate. targum-internal#340.

### There is one look, and it is light — 2026-09-19

"Remove dark mode everywhere," David wrote, and it is gone: the second palette that
`reader.css` carried twice (once for a browser that prefers dark, once for a reader who
chose it), the chart neutrals `words.css` carried the same way, the switch in the bar, in
the account's sheet and on eight pages of their own, the script in every `<head>` that
stamped the choice before first paint, and the one `localStorage` key that survived a
sign-out.

Half of this was decided three days earlier and never written here. **The front door is
light, always (David, 2026-09-16)** — as `landing.css` recorded it, "one page and one
look. A stranger meeting it for three seconds should not meet a second design because
their phone is in night mode."
That covered the landing page and the pages in front of the door — about, legal, the
holding page — and lived only in their stylesheets and in `test_landing.py`. The argument
did not stop at the door. A second theme is a second design to draw, measure and keep:
every contrast ratio in §4 twice, every shadow tier in §13 twice, a ramp in `words.css`
that had once been written out three times over, and a class of bug — a band that turned
pale on a dark page, a letterbox that became the brightest thing on it — that existed
only because a token could flip. One person draws this, and one look drawn well was
worth more than two kept level.

What is **not** dark mode, and stays exactly as it was:

- **§9's ink inversion** — one block per screen on the ink surface — and the
  max-contrast pair. These are dark surfaces on a light page, and they are why §4 still
  has an "on ink" column: the pale cuts of the accent, the teal and the three functional
  hues are what text and marks are on such a block. The bright set is still ink-panel
  only.
- **A film's letterbox**, the keys over a film being watched, and **the public pages'
  band**. Their colours were literals so that they would not flip; they are literals
  still, because a block that inverts the page should say its own values.
- **The favicon's own `prefers-color-scheme` switch** (§11) and the `-dark` marks and
  lockups. The favicon follows the *tab strip*, which is the browser's and may well be
  dark; the marks are for ink surfaces.

What it cost: a reader who liked it loses it, and a page that is light at night is
brighter than some would choose. Nothing is offered in its place — not a dimmer, not a
sepia. If the reader's page is too bright at night, that is a thing to hear from readers
and answer in the page's own tone, once, for everyone.

**Built readers carry the old theme until they are rendered again.** A reader is one
file with its stylesheet and scripts inlined, so every reader built before this day still
has the dark palette, still reads `targum:theme`, and still draws the switch. The shelf
is rendered again as part of shipping this — rendering, not annotating: no annotator is
renamed and `SCHEMA_VERSION` does not move. Until then a phone in night mode gets a dark
reader off a light desk.

`theme.js` had a second job, where a write goes on a page served over HTTP
(`targumKeep`, `targumForget`); that half is `keep.js`. `sync.js` keeps its keep-list,
empty: the next display preference belongs in it. `test_render.py` pins the absence —
no `prefers-color-scheme` in any stylesheet, no `data-theme` on any page — the way
`test_landing.py` already did for the front door. Five palette entries that only a dark
page used left `test_brand.py`. targum-internal#333.


### Three moments in ten minutes, and none of them is a tour — 2026-09-19

David, in the handwritten notes of that day: onboarding should "aim for a 'magic moment'
within 1 minute, another within 3, another within 10", and "the user should have a clear
understanding of all USPs within 10 minutes."

There was one first-run device in the whole product: a line under the reader's bar, "Tap a
word to say how well you know it", and a sentence on the first word's card. Nothing told a
new reader the page could be heard, and the first stranger never found out. And there was
one recorded failure: a tour that opened a word's card on load, which failed eleven
browser tests on "element is not stable" — "a card that seizes the band before anybody has
touched anything is not a tour, it is a page rearranging itself."

So the rule for all three: **a line said once, in place, in answer to something the reader
just did.** No overlay, no step counter, nothing that moves the page unasked, nothing that
leaves the page (Dmitry, 2026-09-16: any notification is fatal), and celebration in type
(§1).

1. **The word, within a minute.** As it was. The arrival opens a text directly
   (2026-09-19, above), and where the reader's subject has a text that can be heard, that
   is the one it opens — because the second moment is impossible on a silent page. A
   reader who named a rung and no subject is routed the same way (2026-09-27).
2. **The voice, within three.** When the first word is marked, the same line, in the same
   place, at the same height, says "Now press play. The page follows the voice, line by
   line." The press puts it away, and it is said once in a browser.
3. **Being remembered, within ten.** The first time What to work on has anything in it, it
   says what it is: "These are the words you marked. We keep them here, and they'll be
   waiting whenever you come back." One visit, and never again. It counts nothing — the
   fold's rule that nothing puts a number on what is waiting is untouched.
   And before that, on the page itself (David, 2026-09-27): the first time a section is
   finished in place, the offer under the ink block — the next part, or the next text —
   says how many of its words the reader already knows, the words the press just marked
   among them: "You already know 14 words in this one." A count of words, never a share;
   in the offer's own row, under its name, so nothing above it moves; said in answer to
   the press and never on load; once in a browser (`targum:taught-the-share`). The number
   is counted by targum's own server and only the number comes back (David on
   targum#476): a page on the shared shelf is built once for everybody, and no list of an
   offer's words reaches the browser. Nothing is said signed out, off a disk, where the
   offer cannot be measured or the count is nought, and the moment waits for a finish
   that has something to say. Not in a playlist, where the press leaves the page. The ink
   block's figures stay this text's own.

What is not here yet, and is the rest of the list David settled the same day: bringing your
own, talking to targum, and "targum remembers what you're having trouble with", which
waits for the events of targum-internal#127. targum-internal#335.

### Time and words on Your Progress, read from the account — 2026-09-20

*(Amended 2026-10-30: two figures, listened and watched as one "Time listening", and the
note under them gone. See "How you got here: two figures, the days active and the words of
the period".)*

"I believe we should track hours and minutes a user has listened and watched, and words
read," David wrote; "this data should be displayed and filterable on Progress."

Nothing measured any of the three. The audio store kept one resume position a text, and
nothing counted a word as read. So there is a record now of what happens in a text
(targum-internal#127: a word looked up, a stretch played, a page turned, a section
finished, where a sitting stopped, a control pressed), and Your Progress has a panel,
**Time and words**, that is a reading of it.

Two things about it depart from how this page was built, and both are on purpose:

- **It is not drawn from this browser's store.** Everything else on Your Progress is —
  "the server only hands over the page". These three figures are the account's reading of
  its own log, because the log is appended and never merged: `/sync` is last-write-wins,
  which is why a day's count is a constant 1, and a tally of seconds written from two
  browsers would be destroyed by the merge that keeps the word list whole. Read from the
  account, a phone and a laptop add up by construction. The cost is that the panel is
  absent signed out — **absent, not nought**: where there is no record the panel is not
  drawn, and where the reader has stopped theirs one quiet line says so.
- **It has filters, on a page that had none but the language.** What the reader was doing
  (reading, listening, watching) and when (all time, thirty days, seven). They narrow
  these figures and nothing else: a day is not in a language and the longest run is not
  in a medium, and the ledger above is untouched.

What it keeps to: real counts of real things (§6) in the ledger's own treatment — hours
and minutes, words, the reading face with tabular numbers — no unit invented, no hue,
because these are counts of what was done and not achievements, so leaf is not theirs. A
figure that is nought is not drawn. **A word is read when its page was turned past or its
section was marked done**, and the panel says so under the figures: never a guess from how
far somebody scrolled. Counted by the line, once in a visit, so a window resized cannot
count a page twice. Time is wall-clock, and a film played with its picture put away was
listened to.

The record itself stands behind `TARGUM_EVENTS`, off unless the deployment says so: the
privacy notice names a legal basis for every category of data, this is a new one, and
the sentence that says so is David's to publish. On the account page the reader has what
was decided — a plain account of what is recorded, a switch that stops it, and an erase
that asks twice. targum-internal#127, #339, #341.


### The weekly goes out unread, and claims nothing — 2026-09-17

`weekly publish` was the gate the whole design rested on: nothing written by a model went
out under the targum name until a person had read it. §6 said so and every issue said so,
twice — a byline, "Compiled by the targum team", and a notice under the reader, "Compiled
by a model from this week's reporting and curated by the targum team before it went out".

David took the gate out. The reasoning is worth keeping because the trade is a real one:
an issue every week is worth more than an issue whenever somebody had a free evening, and
the weekly had been going out when there was time for it. `deploy/weekly-run.sh` writes,
builds, publishes, announces and ships one on a schedule, and nobody reads it first.

- **Both lines come off the page.** Not softened, not reworded: removed. An issue carries
  its sources at the foot and says nothing about how it was made. The alternative on the
  table was a shorter line saying a model compiled it, and the objection to it is that a
  page explaining its own provenance in one sentence invites the reader to stop there —
  the sources are the honest answer and they are still printed.

  This was raised as a cost before it was chosen, and chosen anyway. It is written down
  here so that nobody restores either line thinking it was lost rather than retired.

- **Issues published before today keep their byline**, because they were curated and the
  line is a fact about them. `BYLINE_HE` and `pipeline.byline_for` survive for exactly
  that, and nothing new is composed with an author.

- **Automatic means nobody reads it. It does not mean nothing checks it.** `publish` still
  refuses a level carrying a source's own wording — that is the licence boundary, and it
  was never waivable — and still refuses a level that missed the band it is labelled with.
  The scheduled run never passes `--anyway`. A run that stops has found something.

Built under targum-internal#316.

### A build is on the shelf while it is building — 2026-09-17

"When I upload something via /add or when I start a build a chat, I need a more obvious
place to see the progress → Notifications tab is too easy to miss."

The bell was not wrong about what it fixed. `building.js` records what it replaced: one
pill, fixed at the foot, showing one build at a time, which could not survive leaving the
page that started it. The panel shows every build, newest first, each dismissable, and it
follows the reader from page to page. What it is not is **findable while you are waiting**
— a corner glyph with a count is ambient, and a build you have just started is the
opposite of ambient.

- **A text being built is a row on the shelf, from the moment it starts.** It appears in
  Your uploads with its title and a line saying how far it has got, and becomes the
  ordinary row when it is done. That is where the reader was going anyway; the library is
  the one page that can honestly say "everything of yours is here", and a text that only
  existed in a notification until it finished made that false for the ten minutes it
  mattered. *(Since 2026-09-25 that page is Your targums, and a build is a row at the top
  of it. See "Yours and everyone's".)*

- **The page that started it still narrates it.** `/add` already did and keeps doing it.
  The two are not a duplicate: one is where you are, the other is where you go.

- **The bell keeps everything else** — finished builds, followed series, anything landing
  while the reader is elsewhere.

**Nothing new is fixed at the foot of the window.** §13 ends "nothing is fixed at the foot
of the window but the pill", and the straightforward reading of the note was to put the
old pill back and amend that sentence. This does not, and the reason is worth keeping: a
thing fixed over the page is a thing that covers the page, and the reader already has two
of them. Walking away wanted a *destination*, not a second badge, and the shelf is the
destination.

Not in tension with "any notification is fatal" (2026-09-16), which is about pushing at a
reader who is not there. This is a page telling a reader who is there, and waiting, what
is happening.

Built under targum-internal#317.

### A video text opens as its transcript, and a vertical one is vertical — 2026-09-17

*Amended 2026-10-05 by "A video stands beside its transcript, or large" (#422): it still
opens with its transcript on the page and the picture on, but beside it or large rather
than docked, and there is no full-screen mode of its own. A vertical film is still
vertical, by the same `--film`.*

This reverses "A video text opens as video" below, which is a fortnight old and came from
the first stranger session. That session is still the evidence, so it is worth being exact
about what it proved and what it did not.

The olah's complaint was that she never found out the page could be heard. What answers it
is that the media is **visible and named** when the page opens. The 2026-09-03 entry went
further — the picture is not on beside the page, *it is the page* — and that further step
is the one being withdrawn. A reader who imported an hour of speech to watch it presses one
key; a reader who came to read Hebrew, which is everybody who stays, was handed a film and
had to dismiss it every time.

- **A text carrying a video opens as its transcript, with the picture docked and on.**
  Reading is the default and watching is one press. The picture is still there, still
  named, still the first thing a stranger can say about the page — so the sentence that
  entry was protecting is kept.

- **The preference is stored the other way up, under a new key.** `targum:video-read:`
  records the departure from the old default — a `1` means "this reader chose to read
  alongside" — and inverting its meaning would shut the picture for exactly the readers who
  liked it. `targum:video-watch:` now records the new departure, and the old key is left
  where it is and ignored, the way `targum:video-open` already was. That mistake has been
  made once on this panel and the file says so.

- **A vertical film fills a vertical frame.** The docked panel and the portrait full-screen
  frame both wrote `aspect-ratio: 16 / 9` into the stylesheet, so a phone video — a Short,
  a reel, anything shot upright — sat in a letterbox with two thirds of the frame black.
  The shape is read off the file itself (`videoWidth`/`videoHeight` when the metadata
  arrives) and the frame takes it. Nothing is fetched to learn it; the element already
  knows. A picture taller than it is wide is sized by its height, or a 9:16 at panel width
  would be a column of video down the whole window.

Built under targum-internal#312.

### The library is browsed, not looked up — 2026-09-17

"Library currently is not usable in my opinion," David wrote, and asked for four things:
a reading at his level, straight away; topics rather than kinds of media; what media a
text has without opening a control; and what was added lately.

The four are one diagnosis. The page is a **sortable table with its filters folded away**,
and that is the shape for somebody who knows what they are looking for. Browsing is the
other posture, and the page had no answer for it. `library.js` is honest that the table
was itself a reaction — to a grid of cards that could not be sorted — and it over-corrected
into a spreadsheet.

What stands in its place:

- **Level is a setting; subject is the navigation.** They were two filters of equal
  weight, folded away together. But "at my level" is not a thing to pick each time you
  browse — it is who the reader is — so it sits in the line above the list, in words, as
  part of a sentence rather than as a filter to be found. The subject is what a reader
  browses by, and it is the visible row of chips.
- **"At my level" is the share of a text's words the reader knows**, not the hard-word
  tier. `difficulty` is a fact about the text — how rare its words are in Hebrew — and
  `known` is a fact about this reader and this text. The second is the question the front
  door sells.
- **And the page never opens on an almost-empty shelf**, which is what makes the setting
  safe to have on by default. Two readers would get one: a stranger, where the fallback
  measure is the text's own hard-word share and the page would be making a claim about
  somebody it knows nothing about; and a reader who has marked a dozen words, where every
  row honestly reads 2% known and nothing is in reach yet. So the default is the narrowest
  band that still leaves a screen's worth, and it widens on its own as a vocabulary grows.
  A reader who *picks* a band gets it whatever it leaves, including nothing — that is an
  answer, where the default is a greeting.
- **A row of chips is drawn from the rows that exist, never from the vocabulary.**
  `Tag` runs well past what is filed, on purpose, because the arrival's doors are drawn
  before the texts are tagged into them. On this page an empty door is a dead end. Hebrew
  carries eight subjects with anything behind them, not seventeen. This is the rule the
  kinds already followed.
- **All is the default, and a subject only ever narrows.** Nearly half the Hebrew shelf
  carries no subject at all (232 of 499 on the day this was written). Subject as the
  primary division would hide them; subject as a filter over everything does not.
- **Each chip carries its count.** The two biggest Hebrew subjects are Tanakh and Judaica.
  Unqualified, a row of subjects tells a modern-Hebrew learner this is a religious
  library; with counts it tells them what is actually there.
- **A text says what it carries on its cover.** Audio and video were a word in a cell and
  a select called Media behind the fold. A mark on the cover is read without opening
  anything, which is the whole of the request.
- **Cards for browsing, the table one press away.** This is the shape the page already
  tried and abandoned, and the reason it failed is answered rather than forgotten: the
  complaint was that a card cannot be sorted, so the sortable table stays, as **List
  view**, and the reader's choice is remembered. Covers exist now, which they did not
  when the grid was first drawn.

The cost, stated: the kinds leave the visible row to make room and go in with the other
filters. That has one consequence worth writing down, because it was found on the running
page and not in a test. The page opens a new reader on the Scenes — the first-visit rule
above — and no scene is filed under any subject, so a subject row computed with the kind
still standing vanished entirely on the first visit of every reader who had it. **The kind
is lifted when the subjects are counted, and pressing a subject clears it.** Picking a
subject is going somewhere, not narrowing where you are; the kind is a refinement inside
the place you were. The number on a chip is therefore what pressing it actually leaves.

Nothing here moves the palette, the type or the desk. Built under targum-internal#314.

### The modern shelf reads in a sans — 2026-09-17

2026-08-29 chose Frank Ruhl Libre for everything outside the Tanakh, and gave the reason
below: "A serif on purpose: these pages are parallel text, and a Hebrew sans beside a
Latin serif reads as two documents rather than one." That reasoning is sound and it comes
from the Latin side of the page.

From the Israeli side the association runs the other way. Shown a modern scene on
2026-09-03, the first stranger to use targum — an olah — said before anything else that
she did not like the font: *"too much like these hard to read Torah fonts they always
use."* Serif Hebrew is the siddur, the Tanakh and the Orthodox publisher's shelf.
Everyday Hebrew — news sites, apps, signage, the ulpan handout — is sans. §1 already
names the Orthodox-publisher shelf as a position deliberately avoided; it named it in
colour, and this extends the same avoidance to type, which is where a Hebrew reader
meets it first.

So **the modern shelf is set in Noto Sans Hebrew** and the Tanakh keeps Taamey Frank CLM.
The mechanism needed no work: the face already follows the text rather than the shelf, so
a modern essay quoting one accented verse still takes the biblical face. Noto Sans Hebrew
is SIL Open Font License 1.1, which permits embedding outright, as Frank Ruhl Libre's OFL
did.

**What this costs, stated plainly.** The 2026-08-29 argument is not wrong, and it is now
being overridden rather than refuted: a Hebrew sans beside a Latin serif genuinely does
read as two faces. The judgement is that two faces that each belong to their own language
beats one face that makes the Hebrew look like liturgy — because the reader whose Hebrew
this is notices the second thing and not the first.

**Decided against this card's own gate.** targum-internal#169 said: "ask the next two
Israeli-Hebrew readers the same open question, unprompted. One person's phrase is not a
rule; the same phrase from three is." Those two were never asked. David decided on one
reader's phrase on 2026-09-17 rather than wait. Recorded here because a decision taken
ahead of its own evidence should say so, and because if the next Israeli readers like the
serif, this is the entry to come back to.

### The interface speaks Russian — 2026-09-15

Every word the product says to a reader now comes from `src/targum/strings/<code>.json`
(targum-internal#184), and Russian is the first catalogue filled (#185). David decided
the following the same day; they change or add rules, so they are recorded.

- **The Russian was drafted by a model and shipped.** No review gate: a reader who
  reports a bad line gets it fixed. A native ear still owns the voice.
- **The name stays Latin and lowercase in every language.** «targum — это
  интерактивный двуязычный текст», never Targum and never таргум, because the wordmark
  it names is Latin (§3). `test_brand.py` holds every catalogue to it.
- **Which rules are universal.** No exclamation marks, no emoji, the name as above, and
  every `{blank}` the English has. `test_brand.py` checks them in every language.
- **Which rules belong to a language.** Terseness and the voice (§6) were written for
  English. Russian runs longer and reads a bare statement as curt, so a Russian line
  may take the words the register needs. That is judged by ear, not by test, with
  one exception: a label (three words or fewer, no closing punctuation) may run to 1.6
  times its English or six characters more, whichever is larger, because the button
  it sits in was sized against the English.
- **A desk page says its own language.** Learn, Library, Progress, You, Add, the lists,
  the conversation and the public pages carry `<html lang>` of the language their words
  are in. A reader and its contents page do the same for their chrome: `<html lang>` is
  the language the chrome's words are in, which is the first rendering's where it has a
  catalogue and English otherwise. *Amended 2026-11-03:* the chrome is the reader's
  interface language, not the first rendering's ("A reader's chrome is the reader's
  language"). The text keeps its own language on `data-language` and
  on every source cell, as the entry below says.
- **A visitor is spoken to in their browser's language.** Signed out, a public page
  takes the first `Accept-Language` that has a catalogue; signed in, the interface
  follows the one language the account reads besides English.


### The Hebrew-first audit — 2026-09-14

David asked for a complete review of the product with the Hebrew learner as its user,
and then for every finding to be fixed. The review is the artifact
https://claude.ai/code/artifact/bf361ca0-73da-4d73-8ddc-1958f1f602a4. Most of what it
found broke rules this file already states — Hebrew in a fallback face, Hebrew scaled
below Latin, `left`/`right` where the desk meant the end — and those were simply fixed.
These are the ones that change or add a rule, so they are recorded.

- **Hebrew is isolated where it meets English, and every field takes its own
  direction.** Every text field is `dir="auto"` with `unicode-bidi: plaintext`; a title
  clips on its own isolate, never on the LTR box around it; plain text that carries a
  Hebrew title (a mail subject, a tab title, a notification) wraps it in U+2068 … U+2069
  and leads with the English. Inside anything tagged Hebrew-script, `--reading` and
  `--chrome` are the Hebrew stack, so a component names its face by variable and never
  has to out-specify the `[lang]` rule.

  **Amended 2026-10-06: the bell is a page, not plain text.** Its titles had the
  characters, and David still saw "We're getting {title} ready" scrambled. The direction
  was isolated correctly. The line broke inside a Hebrew title that was too long for the
  room left, and each half was reordered on its own line. So a title the bell puts into
  an English line is a `<bdi>` drawn as an inline block (`.notices-title`): it moves to
  the next line whole, wraps inside itself in its own direction, and carries
  `lang="he"` when it is Hebrew script. U+2068 … U+2069 is still the rule wherever the
  text really is plain: a mail subject, a tab title, a push.
- **A reader page is English chrome around a text.** (Since 2026-11-03 the chrome is the
  reader's interface language: "A reader's chrome is the reader's language".) `<html lang="en">`, the direction
  still the text's, the text's language on `data-language`, and `lang` on every source
  cell as before. A speaker's name is 0.8125rem in the reading face and is heard by a
  screen reader.
- **The translation language has one name: "Translations in".** On You, Add and Your
  Words, and the first visit asks about translations rather than answers. Every
  language list shows the language's own name after English's, and the language menu is
  headed "You're learning", because it changes neither the interface nor the
  translations.
- **The conversation knows how to address the reader in Hebrew.** You carries "In
  Hebrew, targum calls you" — אַתָּה, אַתְּ or Either — kept on the account and said in
  the ledger. Without an answer the model uses forms that do not choose, and it never
  changes the gender of the reader's own words in a recast: a man's רוצה had been
  "corrected" to רוֹצָה.
- **A Library row says how long before it builds.** The first press prices the text
  and a Start reading beside the row is the spend, as the conversation's card and the
  Add page already had it (see "Add is one box" below).
- **A followed instalment is news for ten days.** After that it is the current issue,
  in the bell and in Learn's sheet, whatever this browser has seen.
- **Names on the Library.** The difficulty column is "Hard words", because it counts
  words rare in the language rather than words new to the reader; the register column
  and filter are "Which Hebrew"; the tabs are All texts and Your uploads *(All texts alone since 2026-09-25, with the
  Beit Midrash for Hebrew: see "Yours and everyone's")*. The weekly's
  top edition is "Native": the other two are real Hebrew too.
- **Delete account stands on its own row, in clay, and its second press offers Keep
  my account.** A deleted account signs the browser out and empties its store.
- **Breakpoints.** A `min-width` at 60rem is written 60.01rem, as `reader.css` already
  did once, so a 960px window is one layout and not two at once. The reader's own
  `main` padding and its drawer-as-sheet belong to `body.reader` only.
- **An address that is not a page answers 404, with a page.** It had answered "Coming
  soon" with a 200.

What it does not overturn: "targum" as the name of a built text, the pages on a phone,
the brown-to-leaf ramp on Your Progress, the monospace counts (§5), the reader's
glyph bar (§7), the teal tint on the reader's own conversation lines (§13, phase 2) and
the sheet's "Read here, or go full screen." Each was raised in the review and each is a
decision already recorded here or in a test.


### The picture can be picked up — 2026-09-13

*Superseded 2026-10-05 by "A video stands beside its transcript, or large" (#422): the
picture no longer stands in a corner, and has neither grip, size key nor a full-screen
mode of its own.*

The entry below dated 2026-09-03 said *the picture is never dragged; it docks*, and
argued that a corner solves for good what a drag solves once. David reversed it. It is
the third time a draggable picture has been asked for, this time by the owner directly,
and a rule that has to be defended against the same request three times is a rule the
people using the page are not agreeing with. The
corner answers where the picture may not stand; it does not answer where the reader
wants it, and those are different on every screen and every text.

- **On a wide window the picture is moved by its grip, anywhere in the window**, and
  clamped so it cannot leave it. The grip is a key in the picture's rail, not the frame:
  the picture itself is the play button, and a press on it stays a press. While a
  pointer holds it, it follows the pointer and nothing else (the 2026-09-04 rule); the
  page is laid out again when it is let go of. The arrow keys move it for a keyboard.
- **It is sized from a corner**, the one across from the corner it is held by, keeping
  the picture's shape, between 260px and nine tenths of the window, and never taller
  than the window.
- **Docking is still the default and the start.** A text opens with the picture in the
  reader's corner; the first press of the corner key puts a picked-up picture back
  there and forgets the place. The size survives a dock.
- **A picture put somewhere floats and takes no room.** `room()` stops cutting the pages
  around it, because the reader chose what it covers, and cutting the pages around their
  choice would move the words away from where they put it. This is the one place the
  rule "a control fixed over a page of text takes its room out of the layout" gives way,
  and it gives way only for a place the reader set by hand.
- **Place and size are kept per device**, like the corner, as fractions of the window,
  so a smaller window still has the picture on it.
- **Not on a phone.** Below 60rem the picture is full-bleed in the band and pulled down
  to close; a drag would be a second meaning for the same thumb, and there is nowhere
  else for a full-width panel to stand. Phones keep the two docks. A place kept on a
  wide window waits there for the window to be wide again.

The corner key's name changed with it, from "Move the picture" to "Put the picture in a
corner", because "Move the video" is now the grip's, and two controls answering to the
same name is one name too many.

### The streak is the longest one, and the current one is refused — 2026-09-03

§4 gives `--sun` to "streak milestones, the daily spark", and #34 specified two streaks,
current and longest, when it built the day-activity record. Only the longest is built
(targum-internal#175, built 2026-09-07), and the current one is not unbuilt but refused.

The pull of a current streak comes from the fact that it can be destroyed. That is loss
aversion, the mechanism that makes people play chess at three in the morning — and the
same mechanism that makes them quit for good in the week they break a long one. For a
reading habit measured in years rather than sessions, that trade is bad. A longest run
has none of it: it can be tied or beaten, never lost. It is a count that only rises,
which is the property the whole ledger is built on, so a reader who disappears for a
month comes back to a record intact rather than to a ruin.

So `charts.js` has `longest()` and no function for the run in progress or the gap since
the last reading day; /progress shows the longest quietly beside the other counts; and
it is announced only in the delivered increment at the foot of a finished section, on the
day it rises and on no other, because a longest run never changes except on the day it is
good news. §6 still governs the day chart around it: a missed day is quiet, in the
resting colour, never red. `test_brand.py` pins the absence.

The same entry records the delivery itself: the ledger's increment is put at the foot of a
finished section — the delta, then the standing, for the counts that moved and no others,
in the ledger's treatment, in the flow, with nothing to dismiss and nothing in motion —
because a rating put in front of a reader unbidden is the half of the mechanism that
works, and /progress is a destination.


### Add is one box, for any medium — 2026-09-13

Asked the same day how the Add page could be "more AI native and user friendly, whilst
still allowing users to do manual uploads", and then that it "should be truly media type
agnostic (texts, videos, podcasts, audio notes, etc)". The page was a form: three boxes
to choose between (a file, a link, the text), a Translation toggle, a Transcript toggle
for a recording, and two language pickers, all asked before targum had looked at what
was brought. A stranger had already called the product work (2026-09-03), and this was
the page where that was most true.

Decided, on the preview
https://claude.ai/code/artifact/c1181c3b-1d29-4fa3-ae1f-4b7fd475c838:

- **One box.** It takes a dropped file, several files, a pasted link, pasted Hebrew, or
  a sentence saying what the reader wants. It never asks what kind of thing it was
  given; a line under it says what targum thinks it was, as it is typed.
- **Any medium is the same act.** A book, an article, a podcast episode, a recording, a
  voice note, a video, a subtitle file, a photo of a page: each becomes Hebrew with its
  English beside every line, with its media under it where it has some. The page names
  the medium on the card; it never makes the reader pick one first.
- **What was found, before anything is asked.** A card says what targum read — the
  length, whether a person wrote the subtitles, whether an episode brings its own
  transcript, how much of an article is Hebrew — and puts every decision on one line
  that ends in **Change**.
- **Change is the manual page.** Every control the form had stands behind it, rows that
  do not apply to the medium hidden rather than greyed, open for whoever opened it last.
  Files that belong together are paired without asking — a recording and a subtitle file
  of the same name, a text and its translation in the other script — and the toggles
  return only where the pairing cannot tell.
- **The language is still not guessed.** The page stopped offering "work it out for me"
  because a reader cannot check a guess on a build they are about to pay for
  (`test_the_upload_page_does_not_offer_to_guess_the_language`), and that stands: the summary line names the language the reader last chose, where they
  can see it, and Change is where it is changed. Hebrew, Yiddish and Aramaic share a
  script, so a script could not decide it anyway.
- **Only a description reaches the model.** A file, a link or Hebrew is priced with no
  model at all. A sentence in words is a turn of conversation, is metered like one, and
  the line under the box says so before it is sent. The model finds and prices; the
  reader presses. Its results mix media, because the medium was never the question.
- **The library answers first**, while the words go in, and a refusal says what to do
  instead (a scanned PDF can be read as pictures; a locked link can be looked for
  elsewhere, as an offer, never run unasked).

What it does not overturn: the price before any spend, the model never pressing,
`Library.claim` as the one door, the Add page's reason to exist beside the `+` on the box
(the `+` brings a file while asking; this page is for everything else), and §13 for how
it looks. Other video sites than YouTube are a separate question, not part of this.

### Add is a place again — 2026-09-13

The entry of 2026-09-06 below took Upload out of the nav and made it the `+` on the box,
with the Add page as the card's "More options". Since 2026-09-11 the box lives in a
drawer, and the page it was a door to had no door of its own: a reader who wanted to
bring a text of their own, with a translation or a transcript beside it, had to know to
open the conversation, press `+`, choose a file and then find "More options" — or to
type ⌘K. Its maker asked for the Add page to be reachable from the main navigation, "in
a sleek way".

So the nav is four: Learn · Library · Your Progress · Add. *(Five since 2026-09-24: Your targums is second. See "The shelf says what a text is at a glance".)* Add is last because the order
is how often somebody wants each one, and bringing a text is the rarest of the four. It
is drawn as the other three are — a pill, current in the primary on its own page — and
is the one place whose glyph, a `+`, stands beside its word at a desk as well as over it
on a phone, since the `+` is how the product already says "bring something". On a phone
the bar at the foot takes four columns. The `+` on the box stays: it brings a file while
asking, and the page is for everything else.

### Anybody can speak to targum, and the sheet says where to read — 2026-09-14

Two things David noticed on the same morning. First: "there is no little microphone to
press inside of the chat. This is important. People should be able to talk to targum, and
this should work on both desktop and mobile and on any other device." Speak had been
offered only in a Hebrew conversation, to a reader with modern Hebrew. Since the language
menu (2026-09-13) every other language opens its own conversation, so most conversations
had no microphone at all, and nor did a reader of scripture. So Speak is in every
conversation now. A conversation held in Hebrew is written down as Hebrew; any other lets
the transcriber recognise what was spoken, so a reader of Italian can ask in Italian or in
English. A browser that records records in place. On one that cannot, the press opens the
device's own recorder, and the clip goes up the same way. A spoken line carries what a
typed one does: the conversation's language, and where the reader is in a reader. The box
names that language too: an Italian conversation still said "Write in Hebrew or English".

Second: on Learn "it should be clearer to the user that, while they can comfortably read on
that page, and we do want it to be comfortable, for the best experience they should click
Open and go to the reader page." The sheet's press was a small "Open" at the end of its
head. It now reads **Open the reader**, with the expand corners a window is made
full-size by, filled in the primary at control height. One line beside it says both
halves: "Read here, or go full screen." That line stands only
over a framed reader, beside the press at a desk and over the known share on a phone.
Nothing about the sheet's comfort changes: it is still the reader, working, at the place
it was left.

### The picture's keys say what they do — 2026-09-14

*Superseded 2026-10-05 by "A video stands beside its transcript, or large" (#422): the
picture no longer stands in a corner, and has neither grip, size key nor a full-screen
mode of its own.*

David, looking at a docked video: the controls "don't make it obvious you can drag it or
resize it", and full screen "it's not obvious you can minimise, and it's not obvious how
to go to the transcript". Four glyphs in a column beside the picture were the whole of it.
So the keys carry their words, the way the box's actions already do (§7). At a desk the
docked picture has a bar across its top: **Move**, a grip that fills the bar so the bar is
the thing to take hold of, **Full screen**, the corner and ×; the size handle in its corner
is drawn on a raised ground instead of a faint hatch. Full screen, the two keys are pills
over a dark backing: **Transcript**, which shrinks the picture to its corner beside the
text, and **Close**. On a phone nothing moves or resizes, and the sheet is unchanged.

**And the reader's own keys, 2026-09-19.** The bar's `?` was §7's typed character "as
itself", and the first stranger read it as what a `?` in a corner means everywhere else:
help. She pressed it to be told how the page works and got a table of keyboard shortcuts.
So it says **Keys**, the word the card it opens already has at its head. The `?` key
still opens it, the card still lists `?`, and the button keeps the mark in two places:
behind ⋯ on a narrow window, where the row is already named Keys, and between 60 and
75rem, where the bar has no room for a word (measured: at 1100px it cost a second row). Since
2026-10-05 the bar is one row and Keys is behind ⋯ at every width, a row named Keys ("The
reader's bar is one row", above). What a
stranger was actually looking for is not a help page; it is the first ten minutes
(targum-internal#335). targum-internal#338.

### The language menu carries flags, and the date follows the language — 2026-09-14

*Its flags were retired on 2026-10-09 and came back on 2026-10-10 (David: "bring back
the flags here"), in each row of the menu beside the tick; the button carries none.*

§1 says "no flags" and §10 lists "flag imagery — texts, not countries" among the things
targum never does. David asked for a small flag beside each language in the menu, and
this is the one place that rule now gives way: the language menu, and nothing else. The
flags are drawn, not typed — an emoji flag is an emoji, which §6 still refuses — at the
size of a word's cap height, with the smallest corner the scale has and a hairline round
the white stripes. They are painted in their own national colours, which are not the
palette's and are not meant to be: a flag recoloured into brand neutrals is not the flag.
Hebrew wears Israel's. Yiddish and Aramaic have no country, and wear language flags David
chose the same day: for Yiddish the white flag with two black stripes and a menorah that is
the proposal most often flown for it, and for Aramaic the Jewish Babylonian Aramaic
proposal, two blue stripes round the gate from the Vilna Talmud's title page, which at this
size is drawn as the gate's outline. A language with no flag keeps its width so the names
still line up. Everywhere else, the rule stands: no flag on a shelf, a
card, a text or the identity, because a text is still not a country.

The same day, the date under the greeting stopped being Hebrew's in every language. It
gives the Hebrew date for Hebrew, Aramaic and Yiddish, whose texts keep that calendar, and
the week's portion with it. For French, Italian and Russian it gives the date the way that
country writes it, in its language, with the public holiday when today is one — fixed
dates and the ones that move with Easter, Western for France and Italy, Orthodox for
Russia. Nothing else there moved: one line, the reader's own date first.

The greeting over it is said in that language too, in Latin letters (2026-09-14, David):
Boker tov, Shalom and Erev tov on Hebrew rather than Good morning, so the first words on the
page are ones a reader can say before they can read the script. Yiddish says Gut morgn, Gutn
tog, Gutn ovnt; Russian Dobroye utro, Dobry den, Dobry vecher; Italian Buongiorno until the
evening and then Buonasera, and French Bonjour and then Bonsoir; Aramaic Tzafra tava and
Ramsha tava, and Shlama, peace, in the afternoon. The English is the line's title. Still the
time of day and nothing else — no Shabbat shalom on a Saturday.

### A language with CEFR levels shows them — 2026-09-13

§6 says engagement counts real things and never shows levels, and Your Progress already
departed from it once: Hebrew's ulpan rung, shown as "A guide, not a placement." Every other
language got milestones only, on the ground that a ladder hung off a Russian word list
"would be a score with a letter on it". David decided the opposite for a language that has
a real ladder of its own: **French, Russian and Italian show a CEFR level, and Hebrew shows
its ulpan rung with the CEFR equivalent beside it** ("ב+ bet plus · about A2+"). Yiddish and
Aramaic keep the milestones, with one line saying why: there is no frequency table to
measure a vocabulary in either against. *(Amended 2026-10-25, David: Aramaic gets a
frequency list of our own counting, and with it a ladder, but still no CEFR level. See
"Aramaic climbs from Onkelos to the daf", above.)*

What makes it not a score with a letter on it is that the measure is the one the research
ties the levels to, and the page still says it is a guide. The CEFR is climbed by known
words among a language's commonest five thousand or so — Meara and Milton's measure — with
each level starting halfway between the mean vocabularies Milton and Alexiou (2009) found
for learners of French at that level and the one below: A1 at 250, A2 at 1,350, B1 at
2,000, B2 at 2,400, C1 at 2,750, C2 at 3,300. **Measured for French; Russian and Italian
borrow the figures** until a study covers them, and `level.py` says so. "The commonest five
thousand" is read off the bands a word already carries: the 5,000th form in wordfreq sits
just above the Zipf cut where "moderate" ends in all three languages, so nothing new is
generated or shipped. The ulpan's CEFR equivalents follow CEFR-aligned Hebrew teaching,
which treats aleph to vav as roughly A1 to C2.

What does not move: **a word's band is still not a CEFR level.** A band describes a word
and a level describes a reader, and `annotate/base.py` goes on refusing to call band 3
"B1". The distance line counts words, never points ("Another 100 common words to B1."), the
chip is the one celebration a screen allows, and the chat, told the reader's level so it
can grade what it writes, still never tells the reader what level they are.

### The chrome gets a system of its own: the desk — 2026-09-11

Shown the front page after a night of building on it, its maker said: "there might be a
fundamental issue with our design language. For the UI, we are trying to use the same kind
of e-reader inspired language as in the reader. The result is that the UI looks like a wall
of text, as opposed to an interactive app." He was right, and the cause is §5's first
sentence: "the wordmark face is the reading face — the brand is the page." That rule was
written for the reader, where it is right, and the chrome inherited all of it — the serif
on every heading, hue rationed to 5%, hairlines for surfaces, typed words for icons — so
Learn, the conversation and the library read as more pages of the book, with nothing on
them that looks pressable.

Decided the same morning, in order: the reader and the chrome are **two related
languages** — the page and the desk it lies on; the thing to remember is **the text with
its English beside every line**, so the chrome is a quiet frame that gets you into one;
the chrome speaks in a **sans**, the serif kept for a text's own words; things sit on a
**desk**, cards lifting off it; the app takes **a primary colour of its own**, deep teal,
the one cool hue in a warm product, because the brown accent whispered as a control; the
front page opens with **the text to read and the box side by side**, text first on a
phone. Three risks taken on purpose: the text drawn as **a sheet** lying on the desk with
its first lines; the header as **the ink bar**, the screen's one inverted block; and **a
face of the chrome's own**, Source Sans 3, self-hosted, where §5 had chosen system-ui.
The rules are §13. The preview they were decided on:
https://claude.ai/code/artifact/088d173b-b539-4003-bbdb-268823c30219.

What it does not overturn: everything about the reader. §1's page, §4's hues and
their finish, §5's reading faces and bilingual parity, §7's glyphs, §8's reach, and every
reader entry above stand as they are. The reader fetches nothing, so it keeps
system-ui for its bar and never loads the chrome's face. *(The reader's chrome moves onto the new system on
2026-10-09 — §12, "The boards are the desk"; it still fetches nothing.)* `test_brand.py` widens its
palette, its type scale and its face allowlist by exactly what §13 names, and nothing
else; where a chrome page still carries a reader rule, the chrome rule wins.

### The desk grows up — 2026-09-11

Shown the desk after a day on it, its maker said: "the whole design feels clunky, like
it's from 2016 not 2026." He was right, and what dated it was not the palette, the face or
the voice — those stay — but the grammar it had inherited from §8, written for the
reader: a hairline around every box, corners at 4–8px, controls at 13px with a word in
each, a small-capitals label over every section and column, and nothing that moved.
Decided, in order: the bar is **glass** rather than ink; the phone gets a **bottom bar**
for the three places; corners go to **16 for cards and 24 for sheets**; and the reader's
own chrome — its bar, word card and keys, never the page's lines — follows as a fifth
phase. The plan, with the diagnosis and the page-by-page pass:
https://claude.ai/code/artifact/8408e102-f2aa-4ac3-9da7-3cb2a91ab186.

What this entry changes in the rules: §8's radii and flat-surface bullets now say they
are the reader's page's, and §13 carries the desk's own scale, tiers, tint, glass, three
kinds of button and one curve — and, since the fifth phase, the reader's own chrome
takes them too, its bar on glass and its cards on the floating tier, while the lines of
the page keep §8. `test_brand.py` admits 12, 16 and 24 to the radii and lets a
rule name a corner by its token. What it does not overturn: everything about the reader
— §8 as written still governs the page.

### The front page is named, and answers in place — 2026-09-11

The entry of 2026-09-06 below put one box under the ledger's sentence and sent a typed
line to the conversation page. Shown the page a day later, its maker said what a
stranger would: "this whole design is terribly cluttered, nothing is labeled", "I can't
really tell that it's a chat", "I should not be sent to a new page after making any
prompt", "there is no smooth transition into the next part of the page, just lines",
"remember this is the main front page of the app". So the page is in named parts now.
Under the count, a section called Talk to targum with one sentence saying what it is;
the box; the things most readers ask, each beginning with a verb; and the thread, which
opens in place under them when a line is sent — the conversation page's own script,
run here — in a hairline, because the cards below keep this page's one raised layer.
Under it, Your conversations, named, the last three and a door to all. Then a section
called Read with its own sentence, and the week's issue labelled as this week's. The
parts step down into each other with space, not rules. The conversation page stays,
for the whole list and for a link into one conversation.

*Superseded on 2026-09-11 by §13: the conversation lives on no page, in a drawer opened
from a pill at the foot of every page, so Learn carries no box, no thread and no last
three. Marked 2026-09-15, when David accepted the drawer as the replacement
(targum-internal#235, #237, #238).*

### A silent text can be given a voice, at the reader's press — 2026-09-10

The entry of 2026-09-03 below says a text that carries media opens as its media. This is
its other half, from the notes of 2026-09-10 (targum-internal#246): a Hebrew section
with no recording carries, in This text, one door — "Hear this section" — with what it
costs in the reader's own hours beside it, and nothing else about audio. The press is the
spend, claimed at the estimate and settled to the clip; the section is read aloud a line
at a time so every line has its clock; and the page is written again with the audio in
it, the way an imported recording's is, so it still fetches nothing. Ink for the door,
because it asks the reader to act (§9); the cost in minutes, never money (§6). The door
is drawn only while the voice has a price — an unpriced voice is not for sale, which is
the decision of 2026-09-10, and `speech.priced()` is that condition in code.

*It has had a price since 2026-09-13 (`speech.PRICES`), so the door is on the page: a
Hebrew section with no recording of its own offers it, with the minutes beside it. This
paragraph said the door "is not on any page today" until 2026-09-20, three weeks after
it was.*

### The things most readers ask are buttons — 2026-09-10

The entry of 2026-09-06 below cut "starter chips under the box" as a gimmick. From the
notes of 2026-09-10 — "most prompts will be nearly identical, i.e. give me something to
read; we should suggest the top five to seven things to ask; largely a push-the-button
facility with the option of a custom prompt" — they return, and this records the
reversal so it is not argued again.

What is different from what was cut: the chips are drawn from the record and never from
a list. Each stands only where its condition holds — a text in progress, words saved
this fortnight, words marked known, publishers with feeds — so a stranger sees two and
nobody sees more than seven. They stand under the box on Learn and in the empty state of
the conversation page, and never under an answer: follow-up chips after each reply were
cut the same day and stay cut. And the first of them, "Something to read", never
reaches the model: the page asks the server, the server asks the library the way the
model's own tool would, and what comes back is the card — priced, not started, the
reader's press still the spend. The commonest ask costs nothing, which is the cache the
note asked for.

Ink-bordered pills on paper, working controls with no accent (§4); fixed lines, so a
press is the same ask every time; no counts and no level on any of them.

### The list of conversations is a way back — 2026-09-10

The entry of 2026-09-06 below cut "a History sheet" as a gimmick. From the notes of
2026-09-10 — "need a way to navigate to chat history in the UI" — it returns, and this
records the reversal so it is not argued again. What was true on 2026-09-06 was that the
only door to a past conversation was to already be on the conversation page, and on a
phone the list stood under the whole thread and the box, past everything. What the box
made the front door did not give was a way back to what was said through it.

So: a row writes the conversation into the address, and the address opens what it names,
so a conversation can be linked to and the back button goes to the one before. Each row
says when it was last opened, in a person's words. On a phone the list is a sheet behind
an ink pill at the top of the page — the page's one overlay, with the shadow §8 allows
an overlay — and at a desk it stands in its column as before. And Learn carries the
last three under the box, a hairline line in the weekly's shape, with the door to all
of them: not a card, because the cards below have that page's one raised layer.

*The Learn half is superseded on 2026-09-11 by §13: Learn has no box, so it carries no
last three; the way back to a conversation is the list in the drawer and the address.
Marked 2026-09-15 (targum-internal#238).*

What it does not overturn: the list is titles and times, never counts or a level; the
thread stays the conversation page's raised layer; nothing here is a board of doors.

### A picture is read before it is priced — 2026-09-07

Everything else the `+` brings is priced before a cent is spent. A picture cannot be:
until it is read there is nothing to count, no title, no first line, and a card that
said "a picture" would be asking the reader to buy blind. So the reading happens at the
quote, and it is the one spend before a card. What keeps it honest: the file choice is the
consent, the ceiling is thirty pages and is refused at the door before any is read, the
reservation goes through the same claim a build makes and is settled to the receipt,
every picture read is cached by its bytes so a second drop or the build after the quote
reads for nothing, and the card shows the first lines as read and says in words how many
lines could not be read clearly (§6: a count, never a colour). The reader is never shown
what the reading cost, as with every other price here. Scanned PDFs are not read at all
and are refused by name; that is targum-internal#197's, and the reflow-not-facsimile
decision for pictures is recorded there and in #217.

### A conversation is drawn as the text it becomes — 2026-09-06

`/chat` drew a thread: the reader's lines and targum's, the same ink under a quiet label.
In Hebrew it now draws each line as the pair it will be on the shelf, and reads it the
way a text is read: the moment a reply is whole, its Hebrew lines go through the same
lemmatizer a build uses (`chat/record.py`), and each word comes back to the page with its
dictionary form, its band, and whatever meaning the glossary already holds — never one
bought for the purpose. On the page a word takes its state from the reader's own ledger,
read where the reader keeps it: a word marked known is bare; a word still being learned
carries the reader's own dotted line; a word never met is marked in iris, the hue §4
keeps for what is new, and is counted. A name is not vocabulary and is left alone. A tap
on any of them says its dictionary form and its meaning, or offers to look it up, which
is the reader's press and the reader's spend, the same door a word card in a text opens.

The foot of the thread is the record's summary: how long the conversation has run, in the
minutes it is metered in; how many words the reader has not met; what share of the words
they knew. Real counts off the page and the ledger, never a level. Under them, Save as
targum: the reader's own press on the quote the model's save already hands the page, and
still only a quote — the card's button is the spend, as it is everywhere.

Two things were measured before this was built, so nothing here is a hope. A line costs
the annotator about sixty milliseconds warm and a turn about a fifth of a second, against
a nine-second load paid once and warmed when the workers start
(`scripts/measure_line_annotation.py`; the box's own numbers are still owed). And every
turn now records what share of its vocabulary lay outside the words the model was given
(`outside` on the turn): the number the grading claim rests on, kept where the eval can
read it, and not yet a claim anywhere on the page.

What comes back: the words and phrases the reader saved lately ride in the ledger block,
and the model is asked to bring them back where they fit and, once, to ask the reader to
use two — never as a list, never named as an exercise. The research this rests on says a
saved word wants eight to twelve more meetings; the chat-first products the survey looked
at never return one. Only words a newspaper would use come back: a word saved in Judges
that no newspaper uses stays in Judges.

The English under each line is folded since 2026-09-10 (targum-internal#241). "I would
just ignore the Hebrew and read the English": with the English open under every line,
that is what happened. A tap on the pair opens it — the gesture that opens a word's
gloss — and one Show English at the head of the thread opens all of it, remembered. The
recast stays open: it is the reader's own words and the correction. A reader with no
known words sees it all open, because folded Hebrew is a wall to somebody with no words.

The recast says when it corrected (2026-09-10, targum-internal#242). It was always the
correction — the reader's line said the way a Hebrew speaker says it — and it never said
so: it rendered the same whether or not anything was changed, and "do not lecture" kept
the model from saying why. Now a recast that differs from what the reader wrote in
Hebrew is labelled corrected, the words that changed carry a mark, and the model's one
"~ " line — what changed and the rule, one sentence, in the reader's language — is
folded under it and opened by a tap on the pair; open for a reader with no words yet. A
line that was right, or written in English, gets nothing. The body still does not
lecture; a text written from the conversation carries the recast and never the why.
There is no setting for it: the correction-policy setting cut on 2026-09-06 stays cut.

The page is the viewport since 2026-09-10 (targum-internal#247): head, the thread
filling what is left and scrolling inside itself, the box, the foot — so the box is on
screen at any length of conversation. Who said a turn is told by where it stands, the
reader's lines set in from the start and targum's from the end, the same ink on both, with
the name as the turn's label for a screen reader; an answer appends as it arrives, with a
caret; the thread follows the newest line only while the reader was at the bottom; and a
turn fades in over 200ms, or not at all under prefers-reduced-motion. What it keeps: one
raised layer, the thread; the box a hairline field; no bubbles, no avatars, no second
column, no iframe — the shell cut on 2026-09-06 stays cut.
*(Amended 2026-11-15, David: for the reader's lines, superseded by "Talk is a sheet
over a dimmed page", 2026-10-09 — the reader's lines are in the teal wash at the end
edge, targum's on the card.)*

The line under each Hebrew line is in the language the reader reads (2026-09-10,
targum-internal#243). It was English by name in the contract, whatever the account said
it read into. Now the contract names the reader's language, the record's meanings are
looked up in it, and the read-back builds into it. And the first visit asks the one
thing nothing about a stranger says: a browser that speaks a language the conversation
can gloss in — Russian, today — is asked once, in that language, whether the lines
should be in it. Never a silent guess; the answer changes only on the press. The
conversation itself stays Hebrew for everyone, as decided on 2026-09-06 and confirmed
on 2026-09-10 against easing a new reader in through their own language.

The reason is the chat plan's sentence: where a choice is between a better conversation
and a better record, take the record. Drawing the thread as the text is the record made
visible while it is being made, and it costs no second surface. If the thread ever becomes
the thing people look at and the shelf an afterthought, the design has gone wrong in the
way §1 describes.

### The front door is a question — 2026-09-06

Learn opened with two cards and a list: the text you were in, and everything else. From
the note of 2026-09-05 that asked for "the Lovable of language learning", and from a day
of looking at that product — one box on the front page that makes the thing, then a
conversation beside it — Learn now carries one box under the ledger's own sentence, and
nothing else on the page moves. The box takes a request, a link, a file by its `+`, or a
word, and Speak (on every device since 2026-09-14). A line typed there opens a conversation and
goes to it; nothing is answered on Learn. The `+` is the Add page's whole job in one
press: a file, a picture or a recording is held in the box as a chip until Send, goes up
as it did there, is priced, and the card the model's quote draws is a turn in the
conversation, on Learn too, where the conversation page opens on it the way it opens on
a line. Send with a file in the box is the press: the text builds and opens when it is
ready, and a bare file, or a line that only says "open this", starts no conversation at
all — "when I wrote 'open this' with a file, I didn't want that to be the start of a
conversation." A line that says more is a specification: it is said, with a note of what
was sent so the model answers about the text rather than asking for it, and the card
follows it in the thread as the build's progress. "More options" is the Add page, kept
for a translation or a transcript of the reader's own. (Until 2026-09-07 the card stood under the
box on Learn with a button to press: "I'm chatting, I think I should be pressing Send",
and "I originally just gave the file… it should have been enough to just open it".) Chat is no longer a place in the nav and Upload
is no longer a corner: both are the box. The nav is Learn · Library · Your Progress, and
the conversation page marks Learn, the way Learn's own lists do. (Amended 2026-09-13: Add
is the fourth place again, after Your Progress; the `+` on the box stays.)

What was tried first, and cut the same day, so it is not tried again: a board of three
doors under the box (the text to read, a conversation to have, the week's words) that
drew the day as a task list, on a product two strangers had already called work; a
two-column workspace with the reader framed beside the thread; a strip and a sheet on the
phone; a switch between finding and talking ("I do not intuitively understand what this
switcher means"). The research the doors were built on still stands — a saved word needs
eight to twelve more encounters, using a word is worth more than looking it up — and is
served invisibly: the next text is chosen for the words just saved, the week's words are
delivered at the foot of a section, and the words come back inside the conversation from
the ledger block, with no door and no label.

One conversation, always in Hebrew, was decided the same morning. (*Amended 2026-09-13:*
one conversation per language, since the language menu in §13. Hebrew's is exactly as
decided here. A language without a conversation of its own yet opens in the English find
mode described next, and Aramaic stays there.) The one exception,
decided the same afternoon: a reader whose every text is scripture is not written Hebrew
at. Nobody converses in the Hebrew of Judges, and a model writing it graded to a ledger
of biblical words would be pastiche on the one shelf where every line must be right. That
reader's box finds and answers in English, about the text. (*Amended 2026-09-14:* it is
offered the microphone like everybody else; see "Anybody can speak to targum" above.)
Decided from the shelf (`Library.talks`), because the ledger is one bucket
per language and cannot say which Hebrew a word came from.

What it reverses: the `_nav.html.j2` note of 2026-09-05 that put Chat second because
"Learn is where a returning reader picks up, and the chat is where they go when they do
not know what to pick up". A day later the two are one page, and the gate stands: at
thirty days, does the alpha reader open something she found by asking, unprompted? If she
goes to the library instead, the door was not the problem and the box goes back to a page.

One more door on a page that is not this one: the gloss card in the reader gains Ask,
and the answer lives in the card, two turns at most, about the text — what the form is,
why it is that form here — with "Continue in chat" as the way on. (Amended 2026-09-11:
the card's answer was in English for everyone; it is now in Hebrew at the reader's
level like every other line of the conversation, since a note of where the reader is
decides what the answer is about and never its language. Only a scripture-only shelf
still opens the conversation in English.) The reader
stays a reader: full page, nothing beside it, and still fetching nothing — the card talks
to its own origin the way a gloss does today, on the reader's press. Ask is a working
action and takes the accent; the field and the button are in the thumb registry.

What it does not overturn: one raised layer per view (on Learn, the cards; on the
conversation page, the thread — the box is a hairline field on both); ink for the door
that asks somebody to act and accent for Send; no invented currency; counts, never a
level; a text that carries media opens as its media; the reader is a full page and
fetches nothing.

### targum speaks back — 2026-09-05

Until now every surface here was a page a reader looked at. From a handwritten note of
2026-09-05, targum gains a conversation: a reader asks for something to read, asks what
they know, and — in the slices that follow — asks targum to bring a text in, talks to it
in Hebrew graded to their own ledger, and reads that conversation back as a targum. The
roadmap's "not building" line named conversation and tutoring, and the reason it did is
recorded there with the reversal; this section is only about what it does to the paint.

- **The chat page is chrome, not a reader.** *Readers must fetch nothing* governs the
  self-contained files a build writes, and `test_render.py` holds it there unchanged. The
  chat page talks to its own origin — `POST /chat/say`, an event stream back — under the
  same `POLICY` every served page already takes, with `connect-src 'self'` doing exactly
  the work it was written for. Nothing in that policy moved to make this possible, and
  `test_serve.py` pins that it did not.
- **A conversation is the server's.** Words, reading position and days stay the
  browser's, as `sync.js` has always said. A conversation is written server-side because
  the same one has to be resumable from a client that is not this browser, and because a
  chat is not a reader. The asymmetry is written beside the rule it departs from.
- **A chat that knows your words still may not say a level.** The ledger goes to the
  model so the Hebrew it writes can be graded; what the model says to the reader is the
  counts — §6's "12 days reading", "500 words known" — and never "you are at bet". The
  progress page's "A guide, not a placement" is now a rule the prompt carries too.
- **The English is chrome, the Hebrew is content** — see §6.

What this does not overturn: engagement yes and arcade no, the ledger in serif tabular
numbers, no invented currency, the hue budget, one raised layer per view. A conversation
that starts congratulating people has gone wrong in exactly the way §1 describes.

### A thing that moves under a thumb belongs to the thumb — 2026-09-04

A reader on a phone holds the page in one hand and works it with that thumb. They pull
sheets down, they slide them back up, they catch them halfway — not because targum
taught them to, but because every app they have ever used did. The sheets here answer to
that or they read as broken, and "a little bit of a glitch" is all it takes: the reader
does not think *this animation and this gesture disagree about who owns the transform*,
they think *this is not working properly*, and they are right.

The rule: **while a finger is on something, that thing follows the finger and nothing
else does.** Not the animation that was playing when the finger landed, not a relayout,
not the browser's own idea of what the gesture was for. A sheet caught on its way up
stops where it was caught and goes where it is taken.

What this cost, so nobody re-introduces it: a word's card rises over 220ms, and a CSS
animation outranks an inline style, so the transform the drag wrote could not be seen
while `rise` was running. A thumb landing on a rising card was ignored for the rest of
the animation and the card then jumped to catch up — measured on a phone viewport, the
card went 13.5px → 3.1px → 0.2px, *upward, against a finger pulling down*, and then
leapt 60px in one frame. The fix takes the sheet off its animation at the moment of
touch and pins it where the finger found it.

`test_a_sheet_caught_on_its_way_up_follows_the_finger` holds it, and it is the one
browser test that runs with motion **on**: the rest of the suite sets
`prefers-reduced-motion`, which switches `rise` off, so the path every reader is
actually on had no test and this was invisible.

### A video text opens as video, and the picture never floats — 2026-09-03

The section below reversed the default the same day: a text that carries media opens as
its media. It stopped one step short of the thing it had just argued for. The picture came
on, but it came on beside a page of text, in the band, at the size a panel is — which is
what a reader who has just been told *this is a video* does not see.

Two rules, decided together because they pull opposite ways and only settle as a pair.

- **A text carrying a video sidecar opens full-screen as video, its Hebrew and English
  overlaid as subtitles.** This is the mode a reader lands in. Leaving it for the reading
  page is one press and is remembered per text, the same way the panel's own closure
  already is. It is scoped to the sidecar and nothing else: a text with audio, a text with
  neither, and every page of the Tanakh open exactly as they did.

  This amends the last bullet of the section below — *the player and the picture stay
  occupants of the band* — for video only. The sentence was written when the picture was
  a panel and it is right about the panel; it is wrong about a reader who imported an
  hour of speech to watch it. The reading column keeps its measure in every mode the
  reader can be in with the text in front of them, which is what that sentence was
  protecting. It is not protecting a thumbnail.

- ~~**The picture is never dragged.** It docks.~~ *Superseded 2026-09-13, see "The
  picture can be picked up" above: on a wide window it can be moved anywhere and sized
  from a corner, and the dock described here is the default it starts in and the corner
  key returns it to.* Learn mode puts the video in one of four
  corners, the reader chooses which once and it is remembered, and the dock is a resident
  of the band in the sense "A word's card covers the page on a phone" gives that word: it
  takes its room out of the layout, and the reading is laid out around it.

  The note this came from asked for a draggable player, and the reason it asked is real —
  a picture parked over the sentence being read is the whole complaint. A drag solves that
  once, per session, per device, with a thumb, while reading. A corner solves it for good.
  The rule that a control fixed over a page of text takes its room out of the layout was
  settled five days earlier and it survives this: what changed is where the picture may
  stand, not whether the page is laid out around it.

Written from a note dated 2026-09-03. Built under targum-internal #182.

### A text that carries media opens as its media — 2026-09-03

§1 said *the reader is a reader, not a player*, and the 2026-08-31 departure below leaned on
it to keep the video panel shut until pressed. The sentence was written against the
language-app arcade, and for the reader the research corpus knew: the Biblical autodidact
who reads first and listens beside. Both halves were decided before anyone outside the
household had seen a page.

On 2026-09-03 the first stranger — an olah, a designer, the modern segment the corpus had
almost nothing on — was shown a scene that had a recording. She did not find out it could
be heard, and she said the thing the corpus could not: *I like to start with media and
learn from that; this is just a boring text.* That is not one person's taste. It is the
comprehensible-input method, and it is how the modern learner arrives. David withdrew the
sentence the same day.

What stands in its place:

- **A text with a recording opens with the player standing and named.** Not a button in
  the bar to be discovered, and not a strip that reads as chrome: the first thing a
  stranger can say about the page is that it can be heard. *Reversed 2026-10-05 (David,
  targum-internal#421), see "The reader's bar is one row": the bar's ▶ Listen is now the
  named thing that says so, and the strip stays away until it is pressed. The aim — a
  stranger knows the page can be heard — stands; it is said once, in the bar.*
- **A text with video opens with its picture on.** The toggle stays, so the picture can be
  put away; the default reverses. *Carried further 2026-09-03, see "A video text opens as
  video" above: the picture is not on beside the page, it is the page until the reader
  says otherwise.*
- **Nothing plays until pressed.** Autoplay is the arcade's move, and a reader on a train
  is still a reader. *Amended 2026-09-23, see "A playlist is swiped" in §12: inside a
  playlist a swipe is the press, and the next item plays.*
- **A text with neither opens exactly as before.** The Tanakh page is untouched by this.
- **The text is still the page.** The media is how it opens, not what it is: the player
  and the picture stay occupants of the band, and the reading column keeps its measure.
  *Amended for video 2026-09-03, see "A video text opens as video" above: a text carrying
  a video sidecar opens full-screen with its text as subtitles, and the picture is an
  occupant of the band only in learn mode. Audio is untouched — the player is still an
  occupant, always.*

The other half of the withdrawn sentence — engagement yes, arcade no; streaks and goals as
a ledger in serif tabular numbers — is unchanged and `test_brand.py` still enforces it.
Recorded in the vault: *Targum user session 2026-09-03 — designer olah*. Built under
targum-internal #168.

### A word's card covers the page on a phone; it does not move it — 2026-09-03

The band at the foot of a narrow window was built on one rule: a control fixed over a
page of text takes its room out of the layout, never out of the reading. The sheet, the
keys and the video panel still do. A word's card and a phrase's chip no longer do, and
since 2026-09-14 neither does the menu behind ⋯ (below). They are drawn over the page, the strip, the arrows and the sheet, and the page is
not laid out again for them.

The rule was right for the things that stay and wrong for the thing that lasts a moment.
With the card in the band, every tap on a word cut the chapter into different pages
(measured: 60 pages became 80 with a card up and 60 again when it closed), so the words
in front of the reader changed twice for one look at one meaning, and the reader said so
(targum-internal#155): the screen must not move, and the words on it must not change
until they turn the page. A card over the last lines of a page is a card they can pull
down. A page that moves under their finger is not something they can do anything about.

### Learn on a phone is cards, not a reader — 2026-09-14

The morning's decision put the reader itself on a phone's Learn page, framed and working
under the known share and Open the reader, and the same afternoon a floor was added for
phones too short to read in. Using it on his own phone, David reversed it: "the reading on
mobile learn page had to be a card, not an actual reader", and then "maybe we can have
multiple cards on mobile, giving more choice and a more useful and efficient mobile
experience". A reader in a frame the width of a phone is a reader with half of its own
controls over the text, one line or two of it, and the real reader one press away anyway.

So under 40rem Learn draws a card for every text it would otherwise put behind a door: what
the sheet holds first, a subscription's new instalment, the suggestion, the texts read
lately and the ones followed, each once, each the press to its reader, with All your
targums under them. The row of doors goes with the sheet, because the cards are the
doors. A text the conversation offers opens its reader directly, as on every other page.
At a desk the sheet frames the reader across the row. (The doors chose what it held until
2026-09-18, when the desk got the cards too, as a rail beside the sheet, and the row of
doors left it — targum#294. The card whose text the sheet shows is marked in the rail.)

### The menu behind ⋯ covers the page too — 2026-09-14

The same reasoning, one visit later. Opening ⋯ on a phone laid the chapter out again for
the menu's height: Genesis 1 at 375×667 went from 26 pages to 31, and "1 of 31" and the
arrows then sat over the verse being read (the Hebrew-first audit, R-02;
targum-internal#273). The menu is a visit like the card: open it, change a setting or
don't, put it away. So it is drawn over the page, the strip, the arrows and the sheet,
and the page is laid out again only if a setting inside it changes the page, as Type and
"Pages, or one long scroll" do. A tap on the page still puts it away.

### A daily page carries an artefact, not an invented face — 2026-09-01

*The band below was retired on 2026-09-27 (above): the picture now stands beside the
headline as a card. The rule about what the picture may be is unchanged.*

The daily learning pages take the parasha's band: a seam down the middle, words on the
ink half, a picture on the other. What is in the picture is the decision.

Each cycle shows **something that exists** — the Kaufmann Mishnah, the Aleppo Codex, the
Leningrad Codex, and for Tehillim the sixth-century synagogue floor at Gaza with David and
his lyre on it. What is refused is not a face; it is an invented one.

The line runs between them like this. There is no likeness of Judah the Prince, and every
"portrait" of a sage of the Mishnah is a nineteenth-century artist's guess — printing one
as the hero of a page about his book is a fabrication presented as a fact, and the one
photograph of anything connected to him is CC BY-SA besides, which this shelf refuses
everywhere else and cannot start accepting for a decoration. The Gaza mosaic is the other
thing entirely: a floor a Jewish community laid in 508 and labelled דויד in tesserae, as
much an artefact of how the Psalms were read as a codex is. A picture may be of a thing
and must not be a claim about one. `COVER_RULES` says "no faces" about images a model is
asked to invent, which is the same rule from the other end.

The band was one column here for an afternoon, while the page had no picture, and half of
it was empty black with the headline wrapping inside a column measured for something
standing beside it — which is what a grid built for two things does when it is given one.
Recorded because the fix was to add the picture, not to change the grid.

`assets/manuscripts/README.md` carries the provenance and the licence of each.

### The library folds — 2026-09-01

§9 says one raised layer per view, and the library page's own rule is one row per text in
one list you can sort and sift. Both still hold. What changed is that one row per text
stopped being readable: the Mishneh Torah is thirteen rows of `הלכות …`, Berdichevsky is
thirty-nine stories, the hundred scenes are a hundred, and the Mishnah would be
sixty-three tractates. Three hundred and fifty-two rows is not a shelf somebody browses.

So several texts may now be one row that opens where it stands. It is not a second layer
and must not become one: the collection sits on the same seven-column grid as every other
row, its members line up with everything above them, and what marks them is a hairline
down their leading edge — §9's "if a card needs a card, use a hairline". The disclosure
takes the place of the cover rather than claiming a column of its own, because a column of
its own would push the whole list out of true.

The list stays one list, and the controls still act on all of it: a collection is built
out of the rows that survived the filters, so opening one never shows a text the reader
filtered away, and a search opens what it found rather than reporting one shut row.

### Which Hebrew is five answers, not two — 2026-09-01

The register filter offered Biblical and Modern for as long as the shelf was scripture and
journalism. It was lying to more than half of it. A hundred and fifty-nine entries filed
`modern` were written between 1853 and 1930 — Mapu, Mendele, Ahad Ha'am, Ben-Yehuda's own
journalism, Brenner, Gnessin, Berdichevsky — in a literary Hebrew built deliberately out of
the biblical and rabbinic layers, before anybody spoke the language. The measurement agrees
with the reader: Gnessin comes out at 26–31% hard words against 11–19 for the news filed
beside him.

Five now, and they read oldest to newest: Biblical, Rabbinic, Medieval, Revival, Modern.
Never sorted alphabetically — the field is a ramp a learner climbs, and Modern above
Rabbinic because M precedes R would throw that away. §5's switch was documented for "two
or three answers"; it wraps rather than scrolls, because a filter whose options you cannot
see is not a filter.

### A ritual object may stand on a content page — 2026-09-01

§10 banned ritual objects outright. That was written for the identity, where it still
holds without exception: nothing that stands for targum itself carries a scroll, a
menorah, a crown or a pointer, because the product is a reader for texts and not a badge
for one tradition, and a mark that says otherwise says it on every shelf including the
ones with no Hebrew on them.

A page about the week's Torah portion is not the identity. It is a content surface, about
one text, for somebody who came looking for that text — and refusing it a picture of the
thing it is about was the rule doing a job it was never written for. So on a content
surface a ritual object is allowed, under the conditions the rest of this document already
implies: it is imagery and never chrome, it never enters the mark or the lockup, it is
`aria-hidden` decoration rather than a control, it obeys §9's hue budget, and it never
arrives with the heritage-gold, metallic, bevelled finish §10's first line still bans —
that look is the wrong century whatever it is a picture of.

David's call, recorded here rather than argued in a code comment, and the reason the
paragraph above it now says "in the identity".

### Scripture has a third form of its text — 2026-09-01

A reader shows a sentence two ways: bare, or everything the edition wrote. Scripture now
shows a third — the vowels with the chanting marks taken off — and `/parasha` is why. The
te'amim are the whole point for somebody preparing to leyn and noise on top of the vowels
for somebody still learning to read, and those are the same page.

This is the second time it has been built. The first was a middle step in the vowel switch,
0 to 2, and it went inside a day: three positions on one control is a state to get lost in,
and the word arrows broke on the new form. Neither carries over. It is a **separate
two-position control** — the vowel switch still has its two — and it sits in the ⋯ menu,
where a setting made once by somebody who knows what it is belongs. The arrows work because
the reason they broke was fixed elsewhere in the meantime: `markMap` in `reader.js` derives
a cell's offsets from that cell's own characters, so a form nobody had thought of when it
was written maps like every other. Measured on Ruth: nineteen word spans in both forms,
each carrying its own marks inside its own span.

Every text without cantillation is untouched — two cells, one switch, no second button —
and `test_render.py` holds both halves of that.

**And the page's picture is a scroll.** `/parasha` opens on a band the width of the
window, split down the middle: the words on ink, a photograph of a Torah scroll's columns
beside them. The seam is upright rather than a scrim over the picture, because a headline
set over a photograph *of writing* is a fight whose only win is dimming the photograph
until it stops being one — turning the seam means no word is ever over the picture, so the
type keeps its contrast and the picture keeps its strength. On a phone the seam turns with
the layout and the picture takes the top.

Three things about it are worth writing down. It is §9's one inverted block, spent here.
Its colours are **constants, not tokens** — `#171614`, `#e6e1d8`, `#fffdf9`, `#c8a778`,
every one of them out of §4's table — so the band says its own values. (They were constants for a second reason
until 2026-09-19: the max-contrast pair flipped with the theme, and there is no theme
now.) And the photograph is a stand-in: `assets/scroll/README.md`
says whose it is, that it is CC0, and that a commissioned one is what should ship.

### A reader that carries moving pictures — 2026-08-31

An imported video keeps its pictures, and three rules bend to carry them:

- **The reader folder gains a `video/` sidecar.** The one-file reader stays one file for
  text and sound; a part of video is ten times the whole page, so it is the single thing
  too heavy to inline. It stands beside the file with a relative address — a folder that
  travels to a disk keeps its picture, and the page still fetches nothing from any
  network. `test_render.py`'s no-network rules hold unchanged.
- **The video panel is off by default and toggled** — *superseded 2026-09-03, see "A text
  that carries media opens as its media" above: the picture now opens on.* As written on
  2026-08-31: §1's "a reader is a reader, not a player" stands: the transport is still the
  player strip, the picture is optional, and a reader who never presses the button reads
  exactly the page they had. On a narrow window the panel is an occupant of the band like
  the sheet, the keys and the menu, one at a time; the word cards are drawn over it (see
  "A word's card covers the page on a phone" above).
- **The serve policy's `media-src` gains `'self'`** — for exactly these sidecars, and
  nothing else. The embedded recordings stay `data:`; no address leaves the origin.
- **A video fetched from YouTube links home, at the line being read** (2026-09-02).
  The bar gains one link beside the video toggle — the only control in it that is a
  link — opening YouTube's own page at the second the sentence in front of the reader
  starts. It is drawn as its neighbours are and is second to the toggle: the sidecar
  plays on a plane and the link does not. It appears only where there is a home to go
  to; an uploaded file has none, and a dead "open the original" is a control that
  lies. `test_render.py` pins the address as the third outbound allowance, beside the
  conjugation tables and the licence, each with its reason written next to it.

### The weekly landing carries the press — 2026-08-31

*(Retired 2026-10-09 with the weekly's landing: the marks and the stack stood in its hero,
and the weekly is a page of the desk now — "A series is one page of the desk, for
everyone".)*

The weekly landing page needed to read as news at a glance, and nothing in the identity
says news. Two things now do, and both bend rules written for targum's own paint:

- **Third-party press marks appear in their own colours.** The hero carries "From this
  week's reporting in" followed by the wordmarks of the outlets the issue actually cites
  — and ynet's is red, walla's is orange. §4 and §10 ban those hues for *targum's*
  identity and interface, and still do; an outlet's mark in an outlet's colour is that
  outlet speaking, not us. The marks are nominative attribution, sized to the text
  around them, only ever for outlets cited in the issue on the page. They live in
  `assets/press/` with their licences recorded beside them.
- **The hero's newspaper stack is imagery, and imagery may sit up.** Beside the pitch,
  a small stack of photographed Israeli front pages carries the §9 gloss recipe and the
  `--lift` shadow although it is not a floating overlay. §8's "shadows exist only on
  floating overlays" governs surfaces the interface rests things on; the stack is an
  illustration of an object that casts one. It is `aria-hidden`, square-cornered (a
  newspaper has no radius), printed as it was printed, and never
  carries controls. The photographs are not free files — a front page is a copyrighted
  work — and shipping them was David's decision, made knowingly on 2026-08-31;
  `assets/press/README.md` records which files and what to do if an outlet objects.

### Calls to action are ink, not accent — 2026-08-31

§9 used to give "accent links and primary buttons" one treatment. The accent's calm is
its whole point inside the product, and exactly wrong on the one button a stranger has
to notice: on warm paper, `#7a5c38` whispered. The palette already held the strongest
move it owns — §9's max-contrast pair — so a call to action takes it: ink-filled, paper
text, weight 600, paper-on-ink inside an inverted block. Working buttons inside the
product keep the accent; nothing else moved.

### A landing page has a headline the reader never needs — 2026-08-31

*(Since 2026-10-09 `/weekly` is a page of the desk and has no such headline; the step
stays for the front door's.)*

§5's scale topped out at display 1.75rem, which is right for a page somebody reads and wrong
for the one page that has to be read from across a room. `/weekly` is a stranger's first
introduction to targum, and its headline was the size of a chapter title. The scale gains a
**landing display** step — 2.75rem, 2.25rem on a phone — for the single headline of a public
landing page. It does not appear inside the product, and `test_brand.py` allows it only
because this paragraph exists.

### The knowledge ramp climbs to leaf, not gold — 2026-08-28

§4 described four gold steps for the chart ramp (`#c8a778 → #ab8555 → #8b6840 → #6b4f2e`).
The code stopped painting them: gold on warm paper made every chart on the page read brown,
and §4 gives "known" to leaf by name. The ramp is now tints of `--leaf` mixed against
`--paper`, so "known" is the
most present step on each.

**The structure §4 asks for is unchanged** — one hue, monotone, four steps, the end nearest
the surface clear of it, "known" carrying on both surfaces. Only the hue moved.

### The Hebrew reading face is carried, and there are two of it — 2026-08-29

§5 said the reading stack was Latin-first with `Taamey Frank CLM → Frank Ruhl CLM → SBL
Hebrew` appended, "so nikkud never falls to a platform default." That intent is right. The
mechanism was not, and it failed twice.

**First, appending was slow.** Every pointed Hebrew cluster walked four Latin faces before
reaching one that could carry it, and a base letter with its marks is one cluster to
resolve, not one character. Measured on the Declaration: 901ms to first frame against 5ms.
The reader was not slow; the page could not be laid out. Hebrew got its own stack.

**Second, naming a font is not having it.** None of Taamey Frank CLM, Frank Ruhl CLM or SBL
Hebrew ships with a stock operating system, so every reader fell through to New Peninim MT —
which cannot draw one of the 31 Hebrew accents, nor meteg, paseq, sof pasuq or qamats qatan.
That was invisible while the Tanakh arrived with its accents stripped out. The day it arrived
whole, every accented letter was borrowed from another font, and WebKit substitutes the whole
cluster, so the letter changed size too. A verse came out in two fonts at once.

So targum carries its own, one per register, embedded in the page:

- **Taamey Frank CLM** on the Tanakh — cut for pointed and accented scripture; its accents
  are designed rather than tolerated, and its letters hold one size. Taamey Ashkenaz, beside
  it in the same collection, does not: its shin, mem and final mem draw visibly larger than
  their neighbours, which on a page of verses reads as broken text rather than as a face. Koren Type is the face this shelf would want and it
  is © Koren Publishers Jerusalem, so it is not an option at any price; this is the nearest
  a licence allows.
- **Frank Ruhl Libre** everywhere else — a modern cut of the Hebrew book serif. A serif on
  purpose: these pages are parallel text, and a Hebrew sans beside a Latin serif reads as
  two documents rather than one. **Superseded 2026-09-17: the modern shelf is set in Noto
  Sans Hebrew** — see the entry of that date. The two-face mechanism below is unchanged;
  only which face is the modern one moved.

**A font a page merely names is a font some readers do not have.** Each page inlines only
the face it needs — and which face it needs follows *the text*, not the shelf: a modern
essay that quotes one accented verse takes the biblical face, because the modern one has no
accents in it and a page must be able to draw its own text. `test_render.py` checks the
biblical face against the whole Masoretic repertoire and the modern one against everything
a modern text can hold.

**A third failure, from the fix itself.** `:lang(he)` matches an element's *inherited*
language, so `<html lang="he">` handed the Hebrew face to `<body>` and every wrapper below
it, outranking the `font-family` on `body` — and the English translation column inherited
it. Harmless for as long as the Hebrew stack could not draw Latin at all; the day the page
carried a Hebrew face with Latin glyphs of its own, every translation on the Tanakh shelf
was set in them. The rule matches `[lang|="he"]:not(html)` now: what declares itself
Hebrew, and not the page around it.

Two more consequences worth keeping: the faces are `font-display: block`, and `reader.js`
re-measures on `document.fonts.ready` — a page paginated in a fallback's metrics puts its
last verse outside the window. Taamey Frank CLM is GPL v2 with the font-embedding
exception and Frank Ruhl Libre is OFL, so a reader carrying either is not itself GPL. That
exception is per author rather than per project, and the Culmus collection is mixed — Taamey
David CLM sits beside the others without one — so `assets/fonts/README.md` says how to check
a candidate before shipping it.

**A fourth failure, and the one that reached a reader.** `targum serve` sends a
Content-Security-Policy of `default-src 'none'` with a `data:` exception for images only.
Fonts fall under the default, so the embedded face was refused by policy on every served
page: `document.fonts` reported it as an error and the text fell through the stack to a face
with no accents — the original bug, back. Every check had opened the file directly, where no
policy applies, so every check passed. The policy now names `font-src data:`,
`test_serve.py` pins it, and the lesson is recorded here: **a reader is checked the way a
reader is served.**

### targum talks to the reader, as "we" — 2026-09-13

Until today the product described itself in the third person, in a literary register
("A link. targum reads what is there before it gives a price."). David asked for copy
that talks straight to the reader and is a pleasure to meet — "Thanks for the link.
We're estimating how long it'll take." — everywhere. §6 now says so: "we" to "you",
thanks for what the reader brings, what we are doing now and how long it will take.

What survives from the terse voice below: short lines, one- or two-word buttons, no
exclamation marks, no emoji, the lowercase name, no invented currency, no superlatives.
What does not: the third-person narrator and the refusal to soften. Price language left
the product the same day — the reader pays by the month, so a wait is a time and a cost
is hours. *(Superseded 2026-09-23: a cost is credits, and a credit is a minute. A wait is
still a time, and there is still no price inside the product.)*

### The voice is terser than "reasons given" — 2026-08-24

*Partly superseded on 2026-09-13 by the entry above: still short, no longer impersonal.*

§6 asks for complete sentences with "reasons given", which is what produced 131 words on a
sign-in page. David cut that by half and the terser reading wins. Reasons are still given
where a reader would otherwise be confused about a limit, but not as a default shape for
every message.

## 13 · The desk — the chrome's own system

The reader is the page. Everything around it — home (Your targums), the conversation, the
library, Your Progress, the account, the Upload page — is the desk the page lies on, and is built to be
operated rather than read. Added 2026-09-11; the reasons are in §12. The pages in front of
the door — sign-in, the holding page and its 404, What's built — stand on the desk too
since 2026-09-14 (targum-internal#276): the ground, the chrome's face, the door and the
count as cards, the address in a well, and the call to action still ink (§9) *(the
primary since 2026-10-09 — §12, "The desk's controls are one layer")*.

**Surfaces.** The ground of every chrome page is the desk, `#ece7de`;
things sit on it as cards, `#fffdf9`, raised by their shadow and not by
a line: three tiers — rest `0 1px 2px` at 6%, raised with `0 8px 24px -12px` at 18%
under it, floating with `0 24px 48px -20px` at 28%. A hairline, ink
at 8%, stands only where two same-tone surfaces meet. Two more surfaces: **tint**, the
primary at 9%, which is the ordinary press; and **glass**, the card at 78% under a 12px
blur, which is the bar. The one pure-paper surface, `#fbf9f5`, is the reader's page
— and, on the desk, the sheet: a text drawn as itself — the reader, framed and working,
at the place it was left (`?preview=1`: it draws no bar, keeps its own links in the
frame, sends every other link to the page, and counts a visit at the first press rather
than at being shown), its title, Expand and Open under it — a shadow offset `2px 3px` as
a page casts, no card chrome. The header is glass (decided 2026-09-11; it was the ink bar, `#171614`, for a
morning): sticky, no rule under it, the places as tint pills with the current one in the
primary, the bell and the account as round buttons; the reader keeps its own bar. On a
phone (under 40rem) the four places — Your targums, Library, Your Progress, Upload (2026-10-08, §12) — are a bar at
the foot of the window on glass, a glyph over each word, and at a desk only Upload keeps its
glyph, a `+` before the word; the top bar keeps the mark, the language (its name and badge; no flag since 2026-10-09), the
bell and the account, with find as a row in the account's sheet, and EN · RU too
(2026-10-18, §12, "On a phone, EN · RU is a row of the account's sheet"); the pill
that opens the conversation stands above the bar and says Talk (board HomePhone; it was a
round glyph until 2026-10-09) *(since 2026-11-04 it is an icon in the top bar beside the bell, and nothing floats over a phone's page — §12, "On a phone the AI Assistant is in the bar")*, and every panel comes up
as a sheet from the foot — the bell's, the language's, the account's and the doors' menus
alike — no taller than the screen less a strip of the page, over the page dimmed. Learn (until 2026-10-08, when home became Your targums — §12) on
a phone was quiet (2026-09-14, "the whole page is just way too busy"): the greeting and the
count without the date, and no sheet and no row of doors: a column of cards, one for every
text the page can offer — the one carried on with, a new instalment, the suggestion, what
was read lately, what is followed — each raised on the desk with its cover, what it is to
the reader, its title in its own face, the English, the facts and the known share, the
whole card the press to its reader, and All your targums under them (2026-09-14, below).
No reader is framed on a phone. Fields are wells: no line,
the ground mixed into the card inside, 12px corners, the primary's ring on focus. "One raised layer per
view" (§9) is a reader rule; on the desk every card is raised and the sheet is the
brightest object.

**Colour.** The warm family stays. The primary is teal, `#1f6f6b` on light (5.6:1 on
paper, 5.8:1 as paper text on it) and `#6fb8b3` on ink (7.4:1): links, Send, the
active tab, the selected row, a field's focus, and the "on" state. Calls to action stay
ink-filled with paper text (§9). The brown accent keeps the reader; on the desk it is not
used. The functional hues — leaf, clay, iris, sun — mean what §4 says and nothing else,
so a teal thing is always a control and a green thing is always progress. The wash is
teal at 9%.

**Type.** The chrome speaks in Source Sans 3, self-hosted under its licence (OFL), Latin
subset, on chrome pages only *(and its Cyrillic subset beside it on a page in Russian since 2026-10-21 —
"Russian is carried too", below)*; the fallback is `"Segoe UI", system-ui, sans-serif`.
Section titles 1.25rem/700 *(superseded 2026-10-09: a page's title is the serif at 34px/500 on
the desk under the bar, and a section's the serif at 24px/500 — §12, "The boards are the desk", 2026-10-09)*, card and panel titles 1.0625rem/600, body and controls
0.9375rem, meta 0.875rem, labels 0.6875rem uppercase at 0.08em. The reading serif appears
on the desk only where a text's own words or title appear — the sheet, a card's Hebrew
title, a row in Your Words — and in the wordmark. Hebrew keeps its own faces and leading
and is never scaled (§5). Counts keep tabular figures.

**Layout.** The rem itself scales with the screen on chrome pages — `clamp(16px, 0.35vw +
12.5px, 22px)`: 16 on a phone, about 17 on a laptop, 21 on a television — so one layout
serves a hand and a wall; the reader sets its own type. A 62rem column *(superseded 2026-10-09: 1248px, the `--column` token — §12, "The boards are the desk", 2026-10-09)*, cards on a
12-column grid, 8px base, sections 48px apart
with no rule between them, cards padded 20px, controls 40px tall and 44px under a coarse
pointer (§8). Radii are the desk's own scale: 8 controls, 12 rows and fields, 16 cards, 24 sheets and
floating panels, 999 pills; the sheet's paper stays at 16 so it still reads as a page.
Buttons are three kinds and no more: **filled** in the primary, one per view — Send,
Open, a Follow that is on; **tonal**, tint with the primary's text, the ordinary press;
**ghost**, no fill, for Hide, Close and dismiss *(and since 2026-10-09 **text**, the words
in the primary, and a ghost `.outline` for the boards' line press — §12, "The desk's
controls are one layer")*. All are pills. The bordered word-button
is retired.
The front page is the reader's own highlight (2026-09-11): the sheet across the row at
a reading height, and nothing else. The shelf that stood under it left the same day: the
texts read lately are a menu in the row of doors, Recently read — the last few, and the
way to the whole list at its foot — and a text read through carries a check in leaf in
that menu and in the subscriptions menu beside it, since green is progress (§4). The lists of words and phrases are a
page behind the account, and so are the series to follow. The conversation lives on no
page: one pill in the primary *(in ink since 2026-10-09 — §12, "The boards are the desk", 2026-10-09)*, fixed at the foot of every page, opens it as a drawer —
from the edge on a laptop, up from the foot on a phone — holding the conversation page
framed without its bar (`/chat?embed=1`), loaded when first opened and, at a desk, left
open across pages *(on a phone leaving a page closes it — §12, 2026-10-11)*. What is typed there is answered there; a text it offers opens in the sheet on
Learn and on the reader's own page anywhere else; both frames are same-origin only, in
both directions. Notifications — what is building, what is ready, what landed — are a
bell in the ink bar with a count and a panel under it; nothing is fixed at the foot of
the window but the pill.

**Language.** One menu at the end of the places, on every desk page that is in a
language — Learn, Library, Your Progress, Add, the conversation, You and the lists behind
the account — says which language the page is in and lists the reader's languages under
it, headed "You're learning", each in its own name after English's (§12, 2026-09-14), with
"Your languages" last, where
the list itself is chosen (decided 2026-09-13; it replaced a row of tabs under the
heading that only three pages drew). The button is the bar's own kind, its panel the
bell's. Drawn only when the reader learns more than one language. *(Superseded 2026-10-09: always
drawn, with the language's badge, and without flags — §12, "The boards are the desk", 2026-10-09.)* The choice is kept on
the account, so another device opens in it; opening a text never moves it, because a
reader and its drawer follow their own text. Everything on the desk follows it — the
shelf, the counts and the level, what is suggested, what is added, and the conversation,
which is one per language — and what only Hebrew has (the tracks and scenes on Learn,
"Which Hebrew" on the Library, the followed series) hides under another language rather
than showing Hebrew. A text in two languages, Daniel's Hebrew and Aramaic, is on both
shelves, and a word is kept in the language of the row it was met in. This is not the
switch between finding and talking cut on 2026-09-06: that asked a reader to pick a mode
of one thing; this says which of their languages they are in, which a reader of two
already knows.

**Motion.** One curve, `cubic-bezier(0.2, 0.8, 0.2, 1)`: 240ms for a thing arriving,
160ms for a thing settling or leaving, a press giving to 0.98; none under
`prefers-reduced-motion` (§8).

**What stays the reader's.** *(The reader's own chrome moves onto the new system — teal actions,
the chrome's face, the board's word card, menus as sheets — since 2026-10-09: §12, "The boards are the desk", 2026-10-09. What
follows still holds for the page's lines, and a reader still fetches nothing.)* The page tone, the serif, the hairlines between lines, the
brown, the glyphs in §7, the per-line controls, and the rule that a reader fetches
nothing from any other site and, saved or off a disk, loads no files from anywhere (§12,
2026-10-30) — the drawer in a served reader (2026-09-11) has no address until it is opened. The reader's own chrome — its bar, the word card, the keys, its sheets on a
phone — takes the desk's corners, tiers and glass since 2026-09-11 (phase 5); the
page's lines keep §8 as written.

**Russian is carried too — 2026-10-21** (targum-internal#469). The chrome's face was
carried as a Latin subset, 231 glyphs and none in Cyrillic, so a Russian page set its
letters in the platform's sans — SF on a Mac, Segoe UI on Windows, Roboto on Android — and
its digits, punctuation and Latin names in Source Sans 3: two faces in one line, their
x-heights apart at 0.8125rem, and a different pair on every platform. That fails "one
look" (§14.7) on every desk page in Russian. So Source Sans 3's Cyrillic subset is carried
too, under the same licence as the Latin one (SIL Open Font License 1.1, Adobe's, Reserved
Font Name "Source", `LICENSE.sourcesans3` already in the repository), **only on pages
rendered in Russian**, as a second `@font-face` of the same family whose `unicode-range`
is the Cyrillic block, so the Latin glyphs still come from the Latin file and a page in
English pays nothing. What it costs, measured on the 3.052 release the Latin cut comes
from, subset to U+0400–04FF with № (U+2116) and the non-breaking hyphen (U+2011), the
layout features the Latin cut keeps, inlined as base64: the upright, variable 200–900,
**29.2 kB** (21.9 kB as a file); the italic, at 400 as the carried italic is, **15.1 kB**
(11.3 kB). A desk page in Russian carries both, **+44 kB**, beside the 59 kB of Latin face
it carries today; a reader whose interface is Russian carries the upright alone, as it
does the Latin (2026-10-09), **+29 kB** beside 38 kB. Stopping at U+045F, the letters
Russian and its neighbours use, would save 6 kB upright and 3 kB italic; the block is
carried whole so a Ukrainian or Kazakh name in the chrome is not the one word in another
face. The other way out, dropping Source Sans 3 from `--chrome` under `:lang(ru)`, made a line one
face but a different face on every platform, and was not taken. The serif needs nothing:
Iowan carries Cyrillic on a Mac, and Palatino Linotype and Georgia elsewhere. A reader
still fetches nothing.

**The drawer opens the conversation you were in — 2026-10-22** (David, targum-internal#472,
design's polish 4). Framed, the conversation page never opened the newest conversation by
itself: that was right for Learn's frame, where the front page was a door and not a
thread. Learn went on 2026-10-08, and the drawer is the only frame now, so a reader who
closed it mid-conversation and pressed the pill again landed on the chips. **The drawer
opens the newest conversation when it was seen or opened in the last hour; past that it
shows the chips, as before.** The page itself (`/chat`, unframed) still opens the newest
whenever it is asked. A line handed over from another page still starts a conversation of
its own.


## 14 · Finished — what done means for a surface

Every surface that is live stays live through Launch (David, 2026-10-14, targum-internal#488),
so the work from here is finishing them, and "finished" needs one meaning or it becomes
whatever the last session thought. This is that meaning. A surface's card
(targum-internal#462–#477) is closed when every line below holds, with the evidence on the
card: screenshots for 1, 2 and 7, test names for 8. Added 2026-10-18 (targum-internal#455).

1. **Every state is drawn.** First visit, empty, loading, slow (past 3 s), error, offline,
   signed out, and a reader with a lot: 500 texts, 5,000 words. Each one says what to do
   next, in a line and, where there is one, a press (§8). A state nobody has seen on a
   screen is not drawn, whatever the template says.
2. **Desk 1440 and phone 390.** A screenshot of each state at both widths. No control covers
   text (§13, the band), nothing scrolls sideways, and a control a thumb presses answers
   over 44px (§8).
3. **Keyboard and screen reader.** Every control is reached by Tab, has a name a screen
   reader says, and shows the one focus ring (§4). A Hebrew, Aramaic or Yiddish run
   carries its `lang` and its `dir`.

   **Nothing is hover-only — 2026-10-21** (targum-internal#471). A tooltip is never the
   only place an explanation lives: a `title` is never shown to a phone or a keyboard, and
   most screen readers skip it. A note that matters is a visible quiet line under what it
   explains, or behind a press that says so ("How we count"). Where a mockup or a board
   has no line for it, the line wins over the board. A `title` may repeat what is already
   visible; it may never be the only place a thing is said.
4. **Copy.** Active and plain, we to you (§6), no word from the data layer, every string
   keyed in the catalogue, and Russian present for each of them.
5. **Speed.** On a phone profile the surface is useful in under 1.5 s, and nothing on it
   waits for a model without saying so (§8, slow).
6. **No open P0 or P1** that a beta reader found on this surface (`beta-found`).
7. **One look.** It matches this file, and a design review of it leaves nothing above
   polish.
8. **Pinned.** The states in 1 have tests, so the next change cannot quietly undo them.

**What a machine holds.** Lines 2 to 4 are partly checkable and the checks are named
here, so a check that is renamed or deleted fails the bar rather than leaving it pointing
at nothing (`test_brand.py`, `test_the_finish_bar_names_checks_that_exist`):

- 44px: `test_every_thumbed_control_reaches_44px`, measured in a browser by
  `test_nothing_covers_a_line_while_it_plays`.
- The focus ring: `test_the_focus_ring_is_one_colour`.
- `lang` and `dir`: `test_every_hebrew_run_says_its_direction`.
- Keyed strings: `test_no_script_says_english_without_a_key`.
- Russian present: `test_every_word_a_page_draws_is_said_in_russian`.
- No data-layer words: `test_no_word_from_the_data_layer_reaches_the_screen`.

The rest (whether a state is drawn well, whether a page is quick on a real phone, whether
it looks like one product) is a person's call, made with the screenshots on the card. A
surface is never finished by a test passing.
