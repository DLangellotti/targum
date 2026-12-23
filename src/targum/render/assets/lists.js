/* The two lists of what you are learning: words, and phrases.
 *
 * Both lived on the progress page, next to the charts, which put half of learning on the
 * page you go to for numbers. They belong on Learn, where everything you are working on
 * is. Their own file rather than more of learn.js: this is a working surface with a
 * filter, a search, paging and an editor in it, and learn.js is about a shelf.
 *
 * Reads the same stores the reader writes and writes back to them the same way, so a
 * definition corrected here is corrected in the reader on the next sync.
 */

(function () {
  "use strict";

  /* Words said through the page's `TargumStrings`, looked up when a thing is said: this
     file runs before the page has handed its strings over. Where there are none, the
     English here (targum-internal#184). */
  function t(key, english, fill) {
    var said = window.TargumStrings;
    if (said) return said.t(key, english, fill);
    return english.replace(/\{(\w+)\}/g, function (all, name) {
      return fill && Object.prototype.hasOwnProperty.call(fill, name) ? String(fill[name]) : all;
    });
  }
  function tn(key, count, one, other, fill) {
    var said = window.TargumStrings;
    if (said) return said.tn(key, count, one, other, fill);
    var values = { n: count };
    for (var name in fill || {}) values[name] = fill[name];
    return t(key, count === 1 ? one : other, values);
  }

  var charts = window.TargumCharts;
  var lang = window.TargumLang;
  var el = charts.el;

  /* A meaning is written in one language, and the page it is shown on is written in
   * another. Without this, a Russian definition sat inside a page marked `lang="en"`:
   * read out in the wrong voice, hyphenated by the wrong rules, and — for a right-to-left
   * meaning — punctuated at the wrong end of the line. The reader's own words too: a note
   * belongs to the pair it was written under, the same as the meaning beside it.
   */
  function inTarget(node, code) {
    if (code) {
      node.setAttribute("lang", code);
      node.setAttribute("dir", DIRECTION[code] || "ltr");
    }
    return node;
  }

  // Right-to-left targets, of the languages targum translates into. Small enough to say
  // outright, and it is a fact about scripts rather than a setting.
  var DIRECTION = { he: "rtl", ar: "rtl", yi: "rtl", arc: "rtl" };
  var shortDate = charts.shortDate;
  var STATUS = charts.STATUS;
  var EARLIEST = charts.EARLIEST;
  var KNOWN = charts.KNOWN;

  //: How many rows are drawn before the More button. A vocabulary of four thousand words
  //: is a real thing, and four thousand rows is a page nobody can scroll.
  var PAGE = 200;

  function read(name, fallback) {
    try {
      return JSON.parse(localStorage.getItem(name) || fallback);
    } catch (e) {
      return JSON.parse(fallback);
    }
  }

  function save(name, value) {
    try {
      localStorage.setItem(name, JSON.stringify(value));
    } catch (e) {}
    // Signed in, this reaches the account a moment later; signed out it is a no-op.
    if (window.TargumSync) window.TargumSync.touched();
  }

  /* --- state ---------------------------------------------------------------- */

  var code = null;
  var entry = { words: [], phrases: [] };
  var shown = PAGE;
  //: How many rows each list may draw here, if the page asked for a ceiling. Learn does;
  //: the pages that are only a list do not, and page through with More instead.
  var limits = {};

  //: Called after a word's status changes, so the page above can redraw what depends on
  //: it — the known count on Learn is the same number this list edits.
  var onChanged = null;

  var search = null;
  var filter = null;
  var rowsBody = null;
  var moreButton = null;
  var wordsEmpty = null;

  function at(id) {
    return document.getElementById(id);
  }

  /** The way to the rest of a list, when this page is only showing the top of it. */
  function seeAll(id, total) {
    var link = at(id);
    if (!link) return;
    link.hidden = !total;
    if (total) link.textContent = t("shelf.see-all", "See all {n} →", { n: total });
  }

  function named(names, which) {
    return (names || {})[which] || (which || "").toUpperCase();
  }

  /* --- writing back --------------------------------------------------------- */

  function updateWord(word, changes, restoring) {
    var name = "targum:vocab:" + code;
    var store = read(name, "{}");
    var item = store[word.lemma];
    if (!item) return;
    // A word carried up to known from any other stage it held here — ignored included —
    // was learned here, wherever it was carried up (David, 2026-10-24). Asked before the
    // change lands, because the answer is in the stage it is leaving. Not when an Undo
    // is handing back a known the reader had before they ignored it by mistake: that is
    // the old stage returning, not a word crossing.
    if (!restoring && charts.learnedBy(item.status, changes.status)) {
      item.learned = 1;
    }
    Object.keys(changes).forEach(function (key) {
      item[key] = changes[key];
    });
    item.seen = Date.now();
    // A word known by ear alone was never saved (`at` nought); its first stage saves it.
    if (!item.at && item.status !== null && item.status !== undefined) item.at = item.seen;
    save(name, store);
    Object.keys(changes).forEach(function (key) {
      word[key] = changes[key];
    });
  }

  /* Known by ear, pressed on a row, its card or Practise these (targum-internal#536):
     the ear mark alone, through the one store and the same sync a stage uses. */
  function setEar(word, on) {
    window.TargumVocab.setEar(code, word.lemma, on, word.term);
    word.ear = on ? 1 : 0;
  }

  /* Ignoring a word, and taking it back (QA 2026-10-11, decision D6).
   *
   * Ignore is the fifth step on every row, a word's width from known, and it took the
   * word off the list at once: To work on and All both left it out, and no view showed
   * it again, so a press meant for known lost the word without a sign. Now the row stays
   * where it was for a few seconds, says where the word went and holds Undo under the
   * same finger — the shape a deleted text's row has on home (`shelf.js` `binned`). Undo
   * writes back the stage the word had, through the same store and the same sync the
   * press used. The Ignored tab is where the word is found after that.
   *
   * Held by lemma rather than by the row's object: a press redraws the page from the
   * store (`onChanged`), and the objects it drew from are new ones each time. */
  var IGNORED = 0;
  var UNDO_FOR = 8000;
  var undoing = null;

  function lookup(lemma) {
    for (var n = 0; n < entry.words.length; n++) {
      if (entry.words[n].lemma === lemma) return entry.words[n];
    }
    return null;
  }

  function holdsFocus(node) {
    var now = document.activeElement;
    return !!(node && now && node.contains && node.contains(now));
  }

  // One word held at a time: ignoring a second finishes the first.
  function letGo() {
    if (undoing && undoing.timer) clearTimeout(undoing.timer);
    undoing = null;
  }

  function expire() {
    if (!undoing) return;
    // Never out from under the keyboard: while Undo has focus it waits.
    var row = rowsBody && rowsBody.querySelector && rowsBody.querySelector("tr.held");
    if (holdsFocus(row)) {
      undoing.timer = setTimeout(expire, 1000);
      return;
    }
    letGo();
    renderWords();
  }

  /* A stage pressed on a row or its card. Pressing the stage a word already has keeps
     it, as before. */
  function restage(word, value) {
    var was = word.status;
    var next = value === null ? was : value;
    if (next === IGNORED && was !== IGNORED) {
      letGo();
      undoing = {
        lemma: word.lemma,
        was: was,
        at: Math.max(0, visibleWords().indexOf(word)),
        focus: true,
        timer: setTimeout(expire, UNDO_FOR),
      };
    }
    updateWord(word, { status: next });
  }

  function unignore() {
    if (!undoing) return;
    var lemma = undoing.lemma;
    var was = undoing.was;
    letGo();
    var word = lookup(lemma);
    if (word && word.status === IGNORED) updateWord(word, { status: was }, true);
    said();
    // Back on its row, which takes the keyboard Undo had.
    flushRows();
    var rows = rowsBody && rowsBody.querySelectorAll ? rowsBody.querySelectorAll("tr") : [];
    for (var n = 0; n < rows.length; n++) {
      if (rows[n].getAttribute("data-word") === lemma && rows[n].focus) rows[n].focus();
    }
  }

  // A saved word's frame as the list says it (targum-internal#782): a verb's preposition
  // with a maqaf where it is one letter, as the reader's card writes it, or a noun's
  // gender. "Takes=ל" and "Gender=Fem" are how the account keeps them.
  function frameSaid(frame) {
    var eq = String(frame || "").indexOf("=");
    if (eq < 0) return "";
    var name = frame.slice(0, eq);
    var said = frame.slice(eq + 1);
    if (name === "Takes") {
      return said
        .split(",")
        .filter(Boolean)
        .map(function (one) {
          return one.length === 1 ? one + "\u05be" : one;
        })
        .join(" \u00b7 ");
    }
    if (name === "Gender" && said === "Masc") return "(" + t("lists.frame.m", "m") + ")";
    if (name === "Gender" && said === "Fem") return "(" + t("lists.frame.f", "f") + ")";
    return "";
  }

  // The row an ignored word leaves behind while it can still be taken back.
  function heldRow(word) {
    var tr = el("tr", "held");
    tr.setAttribute("data-word", word.lemma);
    var cell = el("td", "held-cell");
    cell.colSpan = 5;
    var note = el("span", "held-note");
    var term = el("bdi", "term", word.term);
    term.setAttribute("lang", code);
    term.setAttribute("dir", DIRECTION[code] || "ltr");
    // The word wherever the sentence puts it: `{word}` marks the place.
    var sentence = t("lists.ignored.gone", "{word} is in Ignored");
    var at = Math.max(0, sentence.indexOf("{word}"));
    note.appendChild(document.createTextNode(sentence.slice(0, at)));
    note.appendChild(term);
    note.appendChild(document.createTextNode(sentence.slice(at).replace("{word}", "")));
    cell.appendChild(note);
    var undo = el("button", "btn text small held-undo", t("lists.ignored.undo", "Undo"));
    undo.type = "button";
    undo.addEventListener("click", function (event) {
      if (event && event.stopPropagation) event.stopPropagation();
      unignore();
    });
    cell.appendChild(undo);
    tr.appendChild(cell);
    return { row: tr, undo: undo };
  }

  /* Your own words for a word or a phrase, filed under the pair they were written in.
   *
   * The word record used to carry the note, and this page went on writing it there after
   * the reader moved it: into a slot nothing read back, that sync never sent, and that
   * the next pull wrote over — the cell patched itself and the note was gone by morning.
   * The same store the reader writes, the same shape, so a note made here is the note
   * the reader shows.
   */
  function noteMeaning(source, into, term, text) {
    if (!into || !term) return;
    var name = "targum:meanings:" + source + ":" + into;
    var store = read(name, "{}");
    var was = store[term] || {};
    var record = {
      meaning: was.meaning || "",
      note: text || "",
      at: was.at || Date.now(),
      seen: Date.now(),
    };
    if (!record.meaning && !record.note) delete store[term];
    else store[term] = record;
    save(name, store);
  }

  function updatePhrase(phrase, changes) {
    var store = read(phrase.store, "{}");
    var pick = (store[phrase.segmentId] || [])[phrase.index];
    if (!pick) return;
    Object.keys(changes).forEach(function (key) {
      pick[key] = changes[key];
    });
    // The same stamp the reader writes, and for the same reason: it is what tells the
    // account which browser's version of this phrase is the newer one.
    pick.seen = Date.now();
    save(phrase.store, store);
    Object.keys(changes).forEach(function (key) {
      phrase[key] = changes[key];
    });
  }

  /* --- what the server knows about the list ------------------------------------
   *
   * Your Words is one table and a practice card (design.md §12, "Your Words is one table
   * and a practice card", 2026-10-09; boards WordsDesk, WordsPhone and Words{Fr,Ru,Arc}).
   * Three things on it are not in this browser: in how many texts each word was met, a
   * line each word still being learned was met in, and what a row says beside a word's
   * meaning in some languages. `/account/words` answers all three, off builds and lists
   * already on the machine — nothing fetched, nothing spent — and the page hands the
   * answer in here. Signed out there is no answer, and the table is drawn without them.
   */
  var facts = { loaded: false, met: {}, often: 2, practise: [], notes: {} };

  function metIn(word) {
    return facts.met[word.lemma] || 0;
  }

  /* --- the practice card ---------------------------------------------------------
   *
   * "One word at a time, in a line you've read" (board WordsDesk). The words still being
   * learned that the reader met most, each in a sentence from a section they finished,
   * with the word marked, what it means, the line's translation and the five stages. It
   * replaces the fold that stood over the table, which listed the same words a second
   * time (What to work on, targum-internal#103), and keeps its rule: pull and never
   * push. Nothing is due, nothing is counted against the reader, nothing is sent; the
   * card is a view of rows that already exist, and "2 of 10" is where they are in it.
   *
   * The words are settled when the answer arrives and do not move under the hand: a word
   * marked known stays on the card, its stage said under the control, until Next.
   */
  var practising = { at: 0, shown: false };

  function wordFor(lemma) {
    for (var n = 0; n < entry.words.length; n++) {
      if (entry.words[n].lemma === lemma) return entry.words[n];
    }
    return null;
  }

  function practiseItems() {
    return (facts.practise || []).filter(function (item) {
      return !!wordFor(item.lemma);
    });
  }

  function renderPractise() {
    var host = at("practise");
    if (!host) return;
    var items = practiseItems();
    host.hidden = !items.length;
    if (!items.length) return;
    if (practising.at >= items.length) practising.at = 0;
    var item = items[practising.at];
    var word = wordFor(item.lemma);
    var language = item.language || code;

    var where = at("practise-at");
    if (where) {
      where.textContent = t("lists.practise.at", "{n} of {total}", {
        n: practising.at + 1,
        total: items.length,
      });
    }
    var body = at("practise-body");
    if (!body) return;
    body.textContent = "";
    body.classList.toggle("is-shown", practising.shown);

    var well = el("div", "practise-well");
    // Where the line is from: the text's picture, its title, and its part.
    var from = el("p", "practise-from");
    if (window.TargumCovers) {
      from.appendChild(
        window.TargumCovers.picture(
          { name: item.name, title: item.title, language: language },
          { className: "thumb practise-thumb", keyed: keyed }
        )
      );
    }
    var title = el("bdi", "practise-title", item.title || "");
    title.setAttribute("dir", "auto");
    // A Hebrew title is a Hebrew run, with its lang (design.md §14, line 3).
    if (/[֐-׿]/.test(item.title || "")) {
      title.setAttribute("lang", DIRECTION[language] ? language : "he");
      title.setAttribute("dir", "rtl");
    }
    var said = el("span", "practise-place");
    said.appendChild(document.createTextNode(t("lists.practise.from", "From") + " "));
    said.appendChild(title);
    if (item.chapter) {
      said.appendChild(
        document.createTextNode(" · " + t("lists.practise.chapter", "chapter {n}", { n: item.chapter }))
      );
    }
    from.appendChild(said);
    well.appendChild(from);

    // The line, with the word marked where it stands.
    var line = el("p", "practise-line");
    line.setAttribute("lang", language);
    line.setAttribute("dir", DIRECTION[language] || "ltr");
    var text = String(item.line || "");
    var start = Math.max(0, Math.min(text.length, item.start || 0));
    var end = Math.max(start, Math.min(text.length, item.end || 0));
    line.appendChild(document.createTextNode(text.slice(0, start)));
    line.appendChild(el("mark", "practise-word", text.slice(start, end)));
    line.appendChild(document.createTextNode(text.slice(end)));
    well.appendChild(line);

    // On a phone the meaning waits for a press (board WordsPhone): the line is read
    // first, which is the point of meeting a word in one.
    var ask = el("div", "practise-ask");
    ask.appendChild(el("p", "practise-question", t("lists.practise.question", "What does it mean here?")));
    var reveal = el("button", "btn practise-reveal", t("lists.practise.show", "Show the meaning"));
    reveal.type = "button";
    reveal.addEventListener("click", function () {
      practising.shown = true;
      renderPractise();
    });
    ask.appendChild(reveal);
    well.appendChild(ask);

    var meaning = el("div", "practise-meaning");
    var head = el("p", "practise-head");
    var term = el("bdi", "term", item.word || word.term);
    term.setAttribute("lang", language);
    head.appendChild(term);
    var sense = word.note || word.meaning;
    if (sense) head.appendChild(inTarget(el("span", "practise-sense", sense), word.note ? word.into : word.meaningInto || word.into));
    meaning.appendChild(head);
    var note = noteLine(item);
    if (note) meaning.appendChild(note);
    if (item.translation) {
      meaning.appendChild(inTarget(el("p", "practise-translation", item.translation), word.into));
    }
    well.appendChild(meaning);
    body.appendChild(well);

    // The five stages, with the stage's name under them (design.md §12, "The five stages
    // are one control, on every card"), written into the one ledger as the table's are.
    var stage = el("div", "practise-stage");
    stage.appendChild(
      window.TargumVocab.editor({
        status: word.status,
        legend: true,
        ear: !!word.ear,
        onEar: function (on) {
          setEar(word, on);
          renderWords();
          drawHead();
          if (onChanged) onChanged();
        },
        onStatus: function (value) {
          if (value === null || value === word.status) return;
          updateWord(word, { status: value });
          renderWords();
          renderPractise();
          if (onChanged) onChanged();
        },
      })
    );
    body.appendChild(stage);

    var next = el("button", "practise-next", t("lists.practise.next", "Next word →"));
    next.type = "button";
    next.hidden = practising.at >= items.length - 1;
    next.addEventListener("click", function () {
      practising.at += 1;
      practising.shown = false;
      renderPractise();
    });
    body.appendChild(next);

    // The next three, each a press away.
    var coming = items.slice(practising.at + 1, practising.at + 4);
    if (coming.length) {
      var up = el("div", "practise-coming");
      up.appendChild(el("p", "practise-coming-head", t("lists.practise.coming", "Coming up")));
      var list = el("p", "practise-coming-words");
      coming.forEach(function (one, n) {
        var go = el("button", "practise-go", one.word || one.lemma);
        go.type = "button";
        go.setAttribute("lang", one.language || code);
        go.setAttribute("dir", DIRECTION[one.language || code] || "ltr");
        go.addEventListener("click", function () {
          practising.at += n + 1;
          practising.shown = false;
          renderPractise();
        });
        list.appendChild(go);
      });
      up.appendChild(list);
      body.appendChild(up);
    }
  }

  function keyed(path) {
    var key = window.TARGUM_KEY || "";
    if (!key) return path;
    return path + (path.indexOf("?") < 0 ? "?" : "&") + "k=" + encodeURIComponent(key);
  }

  /* What a row or the card says beside a word's meaning, by language (boards WordsFr,
     WordsRu): a French word's false friend, a Russian word's case. The card says the
     case it came in on its own line ("Here: genitive"); a row says the case it mostly
     comes in. Nothing where the server had nothing. */
  function caseName(code) {
    var names = {
      Nom: t("lists.case.nominative", "nominative"),
      Gen: t("lists.case.genitive", "genitive"),
      Dat: t("lists.case.dative", "dative"),
      Acc: t("lists.case.accusative", "accusative"),
      Ins: t("lists.case.instrumental", "instrumental"),
      Loc: t("lists.case.prepositional", "prepositional"),
    };
    return Object.prototype.hasOwnProperty.call(names, code) ? names[code] : "";
  }

  function noteLine(item) {
    if (item && item.case && caseName(item.case)) {
      return el("p", "word-note", t("lists.note.here", "Here: {case}", { case: caseName(item.case) }));
    }
    return null;
  }

  function rowNotes(word, cell) {
    var note = facts.notes[word.lemma];
    if (!note) return;
    if (note.friend) {
      var friend = el("span", "word-note friend");
      friend.appendChild(el("span", "tag friend-tag", t("lists.note.false-friend", "False friend")));
      friend.appendChild(
        document.createTextNode(" " + t("lists.note.not", "not “{word}”", { word: note.friend.looks }))
      );
      cell.appendChild(friend);
    }
    if (note.case && caseName(note.case)) {
      var said = el("span", "word-note");
      said.appendChild(
        document.createTextNode(
          t("lists.note.often-in", "Often in the {case}:", { case: caseName(note.case) }) + " "
        )
      );
      var form = el("bdi", "", note.form || "");
      form.setAttribute("lang", code);
      said.appendChild(form);
      cell.appendChild(said);
    }
  }

  /* A corrected line the reader has not said they know yet carries the one answer it
     had in the fold (targum-internal#290): "I know this", said to the account, since
     that is where the slip lives. It leaves the queue at once, keeps its place in the
     record, and gets its press back if the account could not be told. */
  function knowSlip(id) {
    var key = window.TARGUM_KEY || "";
    var head = { "Content-Type": "application/json" };
    if (key) head["X-Targum-Key"] = key;
    if (typeof fetch !== "function") return Promise.resolve(false);
    return fetch("/slips/" + encodeURIComponent(String(id)) + (key ? "?k=" + encodeURIComponent(key) : ""), {
        method: "POST",
        headers: head,
        body: JSON.stringify({ known: true }),
      })
      .then(function (response) {
        return response.ok;
      })
      .catch(function () {
        return false;
      });
  }

  function slipAnswer(slip) {
    var knew = el("button", "work-known", t("lists.work.known", "I know this"));
    knew.type = "button";
    knew.addEventListener("click", function () {
      var was = rewrote.slice();
      rewrote = rewrote.filter(function (other) {
        return other.id !== slip.id;
      });
      renderRecord();
      knowSlip(slip.id).then(function (ok) {
        if (ok) return;
        rewrote = was;
        renderRecord();
      });
    });
    return knew;
  }

  /* Lines that came back changed (targum-internal#290).
   *
   * Their line above the recast, with the words that changed marked. In the fold they
   * are rows of the Phrases tab; on the phrases list they are the record, every one of
   * them, newest first, with no control on a row.
   *
   * "anki srs is kinda dumb in the sense it doesnt really know what you get wrong beyond
   * what you tell it." This is what it did not know.
   */
  var rewrote = [];
  var corrected = [];

  function slipSaid(slip) {
    var said = el("span", "rewrote-said");
    /* The whole group takes the text's own direction, so the three lines stack against
       the same edge. Without it the reason — English, left to right — sat at the far
       left of a wide row while the Hebrew it is about sat at the right, and a sentence
       about a sentence has to be next to it. The English still reads the way English
       reads; only where it begins moves. */
    said.setAttribute("dir", DIRECTION[slip.language || code] || "ltr");

    var mine = el("bdi", "rewrote-wrote", slip.wrote || "");
    mine.setAttribute("lang", slip.language || code);
    said.appendChild(mine);

    // The recast, with the words the reader did not write marked. Marked rather than
    // coloured alone: a colour is not a difference to somebody who cannot see it.
    var back = el("bdi", "rewrote-recast");
    back.setAttribute("lang", slip.language || code);
    var changed = {};
    (slip.changed || []).forEach(function (word) {
      changed[word] = true;
    });
    String(slip.recast || "")
      .split(" ")
      .forEach(function (word, index) {
        if (index) back.appendChild(document.createTextNode(" "));
        if (changed[word]) {
          var mark = el("mark", "rewrote-changed", word);
          back.appendChild(mark);
          return;
        }
        back.appendChild(document.createTextNode(word));
      });
    said.appendChild(back);

    /* The model's own one sentence, where it gave one. Never more than the one.
       A `bdi` with its own direction: the reason is English with Hebrew words in it,
       and inside a right-to-left block the punctuation at its edges migrates — "Past
       tense: הלכתי, not הלך." came out with the colon on the wrong side of the
       sentence. Isolated, it reads the way it was written, and only where it begins
       follows the block. */
    if (sentenceWhy(slip.why)) {
      var reason = el("bdi", "rewrote-why", slip.why);
      reason.setAttribute("dir", "auto");
      said.appendChild(reason);
    }
    return said;
  }

  /* A correction's reason only where it is a sentence (targum-internal#725, P2 11): some
     carry the model's own label for the kind of slip ("tense"), a machine's word that
     stood under the line as if it were said to the reader. */
  function sentenceWhy(why) {
    var text = typeof why === "string" ? why.trim() : "";
    return !!text && !/^[a-z_ -]+$/.test(text);
  }

  // The corrected lines in the language on show, as the record lists them.
  function correctedHere() {
    return corrected.filter(function (slip) {
      return (slip.language || code) === code;
    });
  }

  /* The record on the phrases list: every line in this language, newest first, the ones
     still to go over with their answer on them. */
  function renderRecord() {
    var heading = at("rewrote-heading");
    var host = at("rewrote-rows");
    if (!host || !heading) return;
    var mine = correctedHere();
    heading.hidden = mine.length === 0;
    host.textContent = "";
    var queued = {};
    rewrote.forEach(function (slip) {
      queued[slip.id] = true;
    });
    mine.forEach(function (slip) {
      var item = el("li", "work-row rewrote-row");
      item.setAttribute("data-slip", String(slip.id));
      opens(item, slipCard(slip));
      item.appendChild(slipSaid(slip));
      if (queued[slip.id]) item.appendChild(slipAnswer(slip));
      host.appendChild(item);
    });
  }

  /* --- a row's card (2026-09-18) ---------------------------------------------
   *
   * "When I click on a word or phrase on any list, I want to be able to open up its
   * card, and interact with it." One card for every list on these pages — the fold on
   * Learn and on Your Words, the word table, Your Phrases and the lines the
   * conversation corrected — so a word opened from a list is the same thing as a word
   * tapped in a text.
   *
   * The reader's card, as far as a list can honestly draw it. It wears the reader's
   * classes (`reader.css` is on every one of these pages) and its one control, the
   * level scale and the note from `TargumVocab.editor`, so the questions are asked the
   * same way in both places. What it cannot draw is what only a text has: the grammar,
   * the root, the sentence it sat in. A ledger row does not carry those, and a card that
   * invented them would be a card that lies.
   *
   * It replaces the editor row that opened under a table row: two ways of opening a
   * word, one of them on some lists and not on others, was the inconsistency this
   * removes.
   */
  var card = null;
  //: The row the card was opened from, so focus goes back to it on the way out.
  var cardFrom = null;

  function ensureCard() {
    if (card) return card;
    card = at("list-card");
    if (!card) {
      card = el("div");
      card.id = "list-card";
      document.body.appendChild(card);
    }
    card.className = "gloss-card list-card";
    card.setAttribute("role", "dialog");
    card.hidden = true;
    // Escape and a press anywhere else put it away, as they do in the reader.
    document.addEventListener("keydown", function (event) {
      if (event && event.key === "Escape" && !card.hidden) closeCard();
    });
    document.addEventListener("click", function (event) {
      if (card.hidden) return;
      var target = event && event.target;
      if (!target) return;
      if (card.contains && card.contains(target)) return;
      // The press that opened it reaches the document too, after the row has had it.
      if (cardFrom && cardFrom.contains && cardFrom.contains(target)) return;
      closeCard();
    });
    return card;
  }

  //: Told when the card goes, for a card opened from another page's list (`openWord`).
  var cardGone = null;

  function closeCard() {
    if (!card || card.hidden) return;
    card.hidden = true;
    card.textContent = "";
    var back = cardFrom;
    cardFrom = null;
    var gone = cardGone;
    cardGone = null;
    if (gone) gone();
    if (back && back.focus && back.isConnected !== false) back.focus();
  }

  /* Beside the row on a desk; a sheet at the foot on a phone, where a panel beside a
     row has nowhere to stand. 40rem is Learn's own line between the two. */
  function place(row) {
    var narrow = window.matchMedia && window.matchMedia("(max-width: 40rem)").matches;
    card.classList.toggle("sheet", !!narrow);
    if (narrow || !row.getBoundingClientRect) {
      card.style.top = "";
      card.style.left = "";
      return;
    }
    var box = row.getBoundingClientRect();
    var gutter = 16;
    var width = card.offsetWidth || 0;
    var left = Math.max(
      gutter,
      Math.min(box.left, (window.innerWidth || 0) - width - gutter)
    );
    card.style.top = box.bottom + (window.scrollY || 0) + 6 + "px";
    card.style.left = left + (window.scrollX || 0) + "px";
  }

  function openCard(row, fill) {
    ensureCard();
    card.textContent = "";
    cardFrom = row;
    var shut = el("button", "list-card-close", "×");
    shut.type = "button";
    shut.setAttribute("aria-label", t("lists.card.close", "Close"));
    shut.addEventListener("click", function (event) {
      if (event && event.stopPropagation) event.stopPropagation();
      closeCard();
    });
    card.appendChild(shut);
    fill(card);
    card.hidden = false;
    place(row);
    shut.focus();
  }

  /** A row that opens a card: by a press anywhere on it but its own controls, or by
   *  Enter or Space when it is the stop the keyboard is on. */
  function opens(row, fill) {
    row.setAttribute("tabindex", "0");
    row.setAttribute("aria-haspopup", "dialog");
    row.classList.add("opens");
    row.addEventListener("click", function (event) {
      var target = event && event.target;
      if (target && target.closest && target.closest("button, input, a")) return;
      openCard(row, fill);
    });
    row.addEventListener("keydown", function (event) {
      if (!event || (event.key !== "Enter" && event.key !== " ")) return;
      if (event.target && event.target !== row) return;
      if (event.preventDefault) event.preventDefault();
      openCard(row, fill);
    });
  }

  /* The lines of a card. Each says one thing and carries its own copy, as the reader's
     do: "copy the word" means three different strings to three readers. */
  function headline(text, language, sounded) {
    var line = el("span", "copy-line");
    var head = el("bdi", "lemma", text);
    head.setAttribute("lang", language);
    line.appendChild(head);
    line.appendChild(window.TargumVocab.copyButton(text, {}));
    // A word's card says it; a phrase or a line is not one word, and is not said here.
    var hear = sounded && window.TargumVocab.hearButton && window.TargumVocab.hearButton(text, language);
    if (hear) line.appendChild(hear);
    return line;
  }

  function meaningLine(own, bought, into) {
    return paintMeaning(inTarget(el("span"), into), own, bought);
  }

  /* Drawn into the node it is given, so a note typed on the card can repaint the line
     above it without the line being swapped out. */
  function paintMeaning(line, own, bought) {
    var sense = own || bought || "";
    line.textContent = "";
    line.className = "meaning" + (own ? " mine" : "");
    if (sense) {
      line.appendChild(document.createTextNode(sense));
      line.classList.add("copy-line");
      line.appendChild(window.TargumVocab.copyButton(sense, {}));
    } else {
      line.textContent = t("lists.card.no-meaning", "No meaning yet. Write your own below.");
    }
    return line;
  }

  /* After a level is said the card has done its job and goes, as the reader's does, and
     every list on the page is drawn again from the one store it was said into. */
  function said() {
    closeCard();
    // The Ignored tab comes and goes with the words it holds.
    drawStageTabs();
    renderWords();
    renderPractise();
    renderPhrases();
    if (onChanged) onChanged();
  }

  function wordCard(word) {
    return function (host) {
      host.appendChild(headline(word.term, code, true));
      if (word.lemma && word.lemma !== word.term) {
        var form = el("span", "form copy-line");
        form.appendChild(document.createTextNode(t("reader.card.from", "from ")));
        var lemma = el("bdi", "", word.lemma);
        lemma.setAttribute("lang", code);
        form.appendChild(lemma);
        form.appendChild(window.TargumVocab.copyButton(word.lemma, {}));
        host.appendChild(form);
      }
      var meaning = meaningLine(word.note, word.meaning, word.note ? word.into : word.meaningInto || word.into);
      host.appendChild(meaning);
      host.appendChild(
        window.TargumVocab.editor({
          status: word.status,
          note: word.note,
          legend: true,
          placeholder: t("vocab.own-meaning", "Your own meaning"),
          // Known by ear, under the scale (targum-internal#536). The card stays open.
          ear: !!word.ear,
          onEar: function (on) {
            setEar(word, on);
            renderWords();
            drawHead();
            if (onChanged) onChanged();
          },
          onStatus: function (value) {
            restage(word, value);
            said();
          },
          onNote: function (text) {
            if (text === word.note) return;
            noteMeaning(code, word.into, word.lemma, text);
            word.note = text;
            // Patched rather than redrawn: the press that ended the typing — usually a
            // level — has not landed yet, and a redraw would take it out from under it.
            paintMeaning(meaning, text, word.meaning);
            renderWords();
          },
        })
      );
      oneNewSentences(host, word);
    };
  }

  /* Sentences where this is the one word you don't know yet (targum-internal#783): from
     Tatoeba, through the account, which knows your words. Hebrew only, for a signed-in
     reader, and not for a word you already know. Drawn when they come; nothing drawn
     where there are none or the ask fails. */
  var oneNew = {};

  function oneNewSentences(host, word) {
    if (code !== "he") return;
    if (!facts.loaded || word.status === 9) return;
    if (typeof fetch !== "function") return;
    var into = word.into || "en";
    var asked = code + ":" + into + ":" + word.lemma;
    var draw = function (sentences) {
      if (!sentences || !sentences.length) return;
      var box = el("section", "one-new");
      box.appendChild(el("h3", "one-new-head", t("lists.one-new.title", "Sentences with this word")));
      var list = el("ul", "one-new-list");
      sentences.forEach(function (one) {
        var item = el("li", "one-new-item");
        var shown = el("details", "one-new-line");
        var line = el("summary", "");
        var said = el("bdi", "term", one.text);
        said.setAttribute("lang", code);
        said.setAttribute("dir", "rtl");
        line.appendChild(said);
        shown.appendChild(line);
        var gloss = el("p", "one-new-gloss", one.said || "");
        gloss.setAttribute("lang", into);
        shown.appendChild(gloss);
        var credit = el("a", "one-new-credit", t("lists.one-new.credit", "Tatoeba, by {name}", { name: one.by }));
        credit.href = one.link;
        credit.target = "_blank";
        credit.rel = "noopener noreferrer";
        shown.appendChild(credit);
        item.appendChild(shown);
        list.appendChild(item);
      });
      box.appendChild(list);
      host.appendChild(box);
    };
    if (oneNew[asked]) return draw(oneNew[asked]);
    var key = window.TARGUM_KEY || "";
    var head = {};
    if (key) head["X-Targum-Key"] = key;
    fetch(
      keyed(
        "/account/word/sentences?language=" +
          encodeURIComponent(code) +
          "&lemma=" +
          encodeURIComponent(word.lemma) +
          "&into=" +
          encodeURIComponent(into)
      ),
      { headers: head }
    )
      .then(function (response) {
        return response.ok ? response.json() : null;
      })
      .then(function (answer) {
        var sentences = answer && answer.sentences ? answer.sentences : [];
        oneNew[asked] = sentences;
        draw(sentences);
      })
      .catch(function () {});
  }

  /* A word not yet on the list, or on it, opened from Home's words to know first
     (design.md §12, 2026-11-05; targum-internal#614): the same card, its meaning the one
     the glossary holds, and its level written to the same ledger a tap in a text writes.
     Opening it marks nothing; only a level pressed does. */
  function openWord(row, word) {
    var language = word.language || code || "he";
    var name = "targum:vocab:" + language;
    var held = read(name, "{}")[word.lemma] || null;
    openCard(row, function (host) {
      host.appendChild(headline(word.lemma, language, true));
      host.appendChild(meaningLine("", word.meaning, word.into || ""));
      if (word.count) {
        host.appendChild(
          el("span", "form", tn("home.card.words.times", word.count, "{n} time in this text", "{n} times in this text"))
        );
      }
      host.appendChild(
        window.TargumVocab.editor({
          status: held && held.status !== null ? held.status : undefined,
          legend: true,
          // Known by ear (targum-internal#536): here too, since this is a word's card —
          // Home's words to know first, and a word tapped in dictation's result (D6).
          // Pressing it writes the ear mark alone and leaves the card open.
          ear: !!(held && held.ear),
          onEar: function (on) {
            window.TargumVocab.setEar(language, word.lemma, on, word.surface || word.lemma);
            if (word.onEar) word.onEar(on);
          },
          onStatus: function (value) {
            var store = read(name, "{}");
            var item = store[word.lemma];
            var now = Date.now();
            if (!item) {
              item = store[word.lemma] = { status: value, surface: word.lemma, band: "", learned: 0, at: now };
            } else {
              if (charts.learnedBy(item.status, value)) item.learned = 1;
              item.status = value;
              if (!item.at) item.at = now;
            }
            item.seen = now;
            save(name, store);
            // Its meaning filed where Your Words reads it, as "Words you may already
            // know" files one; a meaning already there is the reader's own, and stays.
            if (word.meaning && word.into) {
              var into = "targum:meanings:" + language + ":" + word.into;
              var meanings = read(into, "{}");
              var was = meanings[word.lemma] || {};
              if (!was.meaning) {
                meanings[word.lemma] = { meaning: word.meaning, note: was.note || "", at: was.at || now, seen: now };
                save(into, meanings);
              }
            }
            cardGone = null;
            closeCard();
            if (word.onStatus) word.onStatus(value);
          },
        })
      );
    });
    cardGone = word.onClose || null;
    beside(row, word.beside);
  }

  /* On a desk, a card opened from a list in a narrow column stands beside the column, at
     its inline-start and level with the row, so it covers none of the list it came from
     (design.md §14.2). Where the page has no room there it stays under the row. */
  function beside(row, column) {
    if (!column || !column.getBoundingClientRect || card.classList.contains("sheet")) return;
    var box = column.getBoundingClientRect();
    var at = row.getBoundingClientRect();
    var width = card.offsetWidth || 0;
    var gutter = 16;
    var rtl = (document.documentElement.getAttribute("dir") || "") === "rtl";
    var left = rtl ? box.right + gutter : box.left - width - gutter;
    if (left < gutter || left + width > (window.innerWidth || 0) - gutter) return;
    card.style.left = left + (window.scrollX || 0) + "px";
    card.style.top = at.top + (window.scrollY || 0) + "px";
  }

  function phraseCard(phrase) {
    return function (host) {
      host.appendChild(headline(phrase.term, code));
      var meaning = meaningLine(phrase.note, phrase.meaning, phrase.into);
      host.appendChild(meaning);
      host.appendChild(
        window.TargumVocab.editor({
          status: phrase.status,
          note: phrase.note,
          legend: true,
          placeholder: t("vocab.own-meaning", "Your own meaning"),
          onStatus: function (value) {
            updatePhrase(phrase, { status: value === null ? phrase.status : value });
            said();
          },
          onNote: function (text) {
            if (text === phrase.note) return;
            noteMeaning(code, phrase.into, phrase.id && "phrase:" + phrase.id, text);
            phrase.note = text;
            paintMeaning(meaning, text, phrase.meaning);
            renderPhrases();
          },
        })
      );
      // Phrases stay with their text, and the card says which.
      if (phrase.title) {
        host.appendChild(el("span", "form", t("lists.card.kept-from", "Kept from {title}", { title: phrase.title })));
      }
    };
  }

  /* A corrected line: what it should have been, first and largest, since that is the
     thing to learn; what the reader wrote under it, and the model's reason. No scale —
     a sentence has no level — and the row's own answers stay on the row. */
  function slipCard(slip) {
    return function (host) {
      var language = slip.language || code;
      host.appendChild(headline(slip.recast || "", language));
      var wrote = el("span", "form");
      wrote.appendChild(document.createTextNode(t("lists.card.you-wrote", "You wrote ")));
      var mine = el("bdi", "", slip.wrote || "");
      mine.setAttribute("lang", language);
      wrote.appendChild(mine);
      host.appendChild(wrote);
      if (sentenceWhy(slip.why)) {
        var reason = el("bdi", "form", slip.why);
        reason.setAttribute("dir", "auto");
        host.appendChild(reason);
      }
    };
  }

  /* --- the word table ------------------------------------------------------- */

  /* One table (board WordsDesk): the word, what it means, in how many texts it was met,
     its stage by name, and the five stages to change it. Most met first where the
     server said how often, the newest kept first where it did not. */
  function visibleWords() {
    var needle = (search.value || "").trim().toLowerCase();
    var want = filter.value;
    var often = filter.often && facts.loaded;
    var rows = entry.words
      .filter(function (word) {
        // A name or a number is not vocabulary (`charts.kept`): the marking press clears
        // them with the rest and they are never called words (design.md §12, "The foot is
        // one block"). So the tabs list what the head counts, and "Done, and mark 79
        // words known" is 79 rows under Known, not 119 with 2008 and חולון among them
        // (QA, 2026-10-12). Under Ignored they stay, so one ignored can be put back.
        if (want !== String(IGNORED) && !charts.vocabulary([word]).length) return false;
        if (want === "learning") {
          if (!(word.status >= 1 && word.status <= 3)) return false;
        } else if (want === "all") {
          // All that is on the list, which is what the head counts: an ignored word is
          // not vocabulary (`charts.kept`), and has its own tab since D6. A word known by
          // ear and never marked when reading is here too, "Not marked" (#536).
          if (word.status === IGNORED) return false;
        } else if (String(word.status) !== want) {
          return false;
        }
        if (often && metIn(word) < facts.often) return false;
        // Known by ear narrows whichever stage is open (targum-internal#536): All and it
        // is every word known by ear, Known and it the words known both ways.
        if (filter.ear && !word.ear) return false;
        if (!needle) return true;
        return (
          word.term.toLowerCase().indexOf(needle) > -1 ||
          word.lemma.toLowerCase().indexOf(needle) > -1 ||
          word.meaning.toLowerCase().indexOf(needle) > -1
        );
      })
      .slice()
      .reverse();
    if (facts.loaded) {
      // Stable, so words met equally often keep the newest-kept order they came in.
      rows = rows
        .map(function (word, n) {
          return { word: word, n: n };
        })
        .sort(function (a, b) {
          return metIn(b.word) - metIn(a.word) || a.n - b.n;
        })
        .map(function (pair) {
          return pair.word;
        });
    }
    return rows;
  }

  /* --- where a word was met ------------------------------------------------
   *
   * "Met in 2 texts" is a press (targum-internal#497, a beta reader: "link the full text
   * here so when looking at the word, I can find it immediately … context is king"). It
   * opens a short list under the row, the texts the word was met in, finished latest
   * first; each opens its text at the line the word first came round in, with the word
   * marked there (`reader.js`, `?met=`). Asked of `/account/met` on the first press for
   * a word and kept: off builds already on this machine, nothing fetched from anywhere
   * else, nothing spent. One list open at a time.
   */
  var metOpen = "";
  var metFocus = "";
  var metSaid = {};

  function metButton(word, label) {
    var press = el("button", "met-open", label);
    press.type = "button";
    press.setAttribute("data-word", word.lemma);
    press.setAttribute("aria-expanded", metOpen === word.lemma ? "true" : "false");
    press.title = t("lists.met.where", "See where you met it");
    press.addEventListener("click", function (event) {
      if (event && event.stopPropagation) event.stopPropagation();
      metOpen = metOpen === word.lemma ? "" : word.lemma;
      metFocus = word.lemma;
      // Asked again after a failure: a second press is what "try again" means here.
      var was = metSaid[word.lemma];
      if (metOpen && (!was || was.failed)) askMet(word.lemma);
      renderWords();
    });
    return press;
  }

  // An address of the reader's with the pass key, which goes before the sentence named
  // after the `#`, not after it.
  function keyedAt(href) {
    var at = href.indexOf("#");
    return at < 0 ? keyed(href) : keyed(href.slice(0, at)) + href.slice(at);
  }

  function askMet(lemma) {
    metSaid[lemma] = { waiting: true };
    var key = window.TARGUM_KEY || "";
    var head = {};
    if (key) head["X-Targum-Key"] = key;
    var asked = code;
    var done = function (said) {
      // An answer that comes back after the language changed is the other list's.
      if (code !== asked) return;
      metSaid[lemma] = said;
      if (metOpen === lemma) renderWords();
    };
    if (typeof fetch !== "function") return done({ failed: true });
    fetch(
      keyed("/account/met?language=" + encodeURIComponent(code) + "&lemma=" + encodeURIComponent(lemma)),
      { headers: head }
    )
      .then(function (response) {
        return response.ok ? response.json() : null;
      })
      .then(function (answer) {
        done(answer && answer.texts ? answer : { failed: true });
      })
      .catch(function () {
        done({ failed: true });
      });
  }

  function metRow(word) {
    var tr = el("tr", "met-row");
    var cell = el("td", "met-cell");
    cell.colSpan = 5;
    var said = metSaid[word.lemma] || { waiting: true };
    if (said.waiting) {
      cell.appendChild(el("p", "met-note", t("lists.met.finding", "Finding the texts…")));
    } else if (said.failed) {
      /* Offline said as offline, and Try again a press rather than words
         (targum-internal#725, P2 5). */
      var offline = typeof navigator !== "undefined" && navigator.onLine === false;
      var sentence = offline
        ? t("lists.met.offline", "You're offline. This list opens when you're back online.")
        : t("lists.met.failed.short", "We couldn't open that list just now.");
      var retry = function () {
        askMet(word.lemma);
        renderWords();
      };
      if (window.TargumFault && window.TargumFault.line) {
        var line = window.TargumFault.line(sentence, retry);
        line.classList.add("met-note");
        cell.appendChild(line);
      } else {
        cell.appendChild(el("p", "met-note", sentence));
      }
    } else if (!said.texts.length) {
      // Counted, but no longer on the shelf to open: a text deleted since it was read.
      cell.appendChild(el("p", "met-note", t("lists.met.gone", "We can't find those texts any more.")));
    } else {
      var list = el("ul", "met-texts");
      said.texts.forEach(function (text) {
        var item = el("li");
        var go = el("a", "met-text");
        go.href = keyedAt(text.href);
        var title = el("bdi", "met-title", text.title || "");
        title.setAttribute("dir", "auto");
        // A Hebrew title is a Hebrew run, with its lang (design.md §14, line 3).
        if (/[\u0590-\u05ff]/.test(text.title || "")) title.setAttribute("lang", DIRECTION[code] ? code : "he");
        go.appendChild(title);
        if (text.chapter) {
          go.appendChild(
            document.createTextNode(" · " + t("lists.practise.chapter", "chapter {n}", { n: text.chapter }))
          );
        }
        item.appendChild(go);
        list.appendChild(item);
      });
      cell.appendChild(list);
      if (said.more) {
        cell.appendChild(
          el("p", "met-note", tn("lists.met.more", said.more, "And {n} more text.", "And {n} more texts."))
        );
      }
    }
    tr.appendChild(cell);
    return tr;
  }

  function stageName(status) {
    // Known by ear and never marked when reading: no stage to name (targum-internal#536).
    if (status === null || status === undefined) return t("lists.stage.unmarked", "Not marked");
    if (status === KNOWN) return t("vocab.step.known.title", "Known");
    if (status === 0) return t("lists.stage.ignored", "Ignored");
    return t("vocab.step." + status, ["", "New to you", "Still learning", "Almost known"][status] || "");
  }

  /* The first screenful first (targum-internal#725, P2 8). On a phone the rows stand
     one under another, each its own grid, so a row drawn a frame later moves nothing
     above it: the first FIRST_ROWS are drawn and painted, and the rest of the page of
     rows is added after that frame, on the page's first draw only. 2,000 words took
     1.96 s to a first row on a phone, most of it laying out two hundred rows of five stages, a Copy and a Hear each that
     nobody can see yet. At a desk the rows are a table's, whose columns are as wide as
     their widest cell, so there every row is drawn at once, as before. */
  var FIRST_ROWS = 20;
  var pending = null;
  var firstDraw = true;

  function laterRows(rest, drawRow) {
    // Asked of the window, never of the rows: their style hangs on the list's own width
    // (`yours.css`, the container query at 48rem), and asking it lays out every row
    // drawn so far. A window that narrow holds a list that narrow; a wider window whose
    // list is folded anyway draws every row at once, as before.
    var folded =
      typeof window.requestAnimationFrame === "function" &&
      typeof window.matchMedia === "function" &&
      window.matchMedia("(max-width: 48rem)").matches;
    if (!folded) {
      rest.forEach(drawRow);
      return;
    }
    var mine = (pending = { rest: rest, draw: drawRow });
    window.requestAnimationFrame(function () {
      setTimeout(function () {
        if (pending === mine) flushRows();
      }, 0);
    });
  }

  // The rows still to come, drawn now: before anything looks a row up.
  function flushRows() {
    var was = pending;
    pending = null;
    if (was) was.rest.forEach(was.draw);
  }

  function renderWords() {
    if (!rowsBody) return;
    var rows = visibleWords();
    // A word just ignored keeps its place, held with its Undo.
    var held = undoing && lookup(undoing.lemma);
    if (undoing && (!held || held.status !== IGNORED)) {
      letGo();
      held = null;
    }
    if (held && rows.indexOf(held) < 0) rows.splice(Math.min(undoing.at, rows.length), 0, held);
    var cap = limits.words || 0;
    var drawing = cap ? rows.slice(0, cap) : rows.slice(0, shown);
    var hadUndo = holdsFocus(rowsBody.querySelector && rowsBody.querySelector("tr.held"));
    // A "Met in" press keeps the focus through the redraw its answer brings.
    var focused = document.activeElement;
    if (!metFocus && focused && focused.classList && focused.classList.contains("met-open")) {
      metFocus = focused.getAttribute("data-word") || "";
    }
    // A redraw drops the rows a draw before it was still to add (`laterRows`).
    pending = null;
    rowsBody.textContent = "";
    var table = at("word-table");
    if (table) {
      // The column only where something was met: an empty column is a question nobody
      // can answer yet.
      table.classList.toggle(
        "has-met",
        facts.loaded &&
          entry.words.some(function (word) {
            return metIn(word) > 0;
          })
      );
      table.classList.toggle("is-rtl", DIRECTION[code] === "rtl");
      // No words at all: no column heads over nothing, only the line that says what fills
      // the list (Your Words QA, 2026-10-20).
      table.hidden = !entry.words.length;
    }
    function drawRow(word) {
      if (word === held) {
        var holding = heldRow(word);
        rowsBody.appendChild(holding.row);
        // Focus follows the press to Undo, and stays on it through the redraws the press
        // brings with it.
        if ((undoing.focus || hadUndo) && holding.undo.focus) holding.undo.focus();
        undoing.focus = false;
        return;
      }
      var tr = el("tr");
      tr.setAttribute("data-word", word.lemma);

      var term = el("td", "word-cell");
      var bdi = el("bdi", "term", word.term);
      bdi.setAttribute("lang", code);
      term.appendChild(bdi);
      // What it came with in its line, after it: חיכה ל־, שולחן (m) (targum-internal#782).
      var framed = frameSaid(word.frame);
      if (framed) {
        var frame = el("bdi", "frame", framed);
        if (framed.charAt(0) !== "(") frame.setAttribute("lang", code);
        term.appendChild(document.createTextNode(" "));
        term.appendChild(frame);
      }
      // In the word's own cell rather than a column of its own: a copy is about the
      // word, and the table has its columns to hold on a phone.
      term.appendChild(window.TargumVocab.copyButton(word.term, {}));
      // And its sound, as its card says it (targum-internal#498), where the voice reads
      // the language and a server is behind the page.
      var hear = window.TargumVocab.hearButton && window.TargumVocab.hearButton(word.term, code);
      if (hear) term.appendChild(hear);
      // The dictionary form under the word it was met as, where the two differ: a column
      // of its own was mostly empty (board WordsDesk).
      if (word.lemma !== word.term) {
        var form = el("bdi", "term form", word.lemma);
        form.setAttribute("lang", code);
        term.appendChild(form);
      }
      // How a French word is said, under it (board WordsFr), where the server could say.
      var note = facts.notes[word.lemma];
      if (note && note.said) term.appendChild(el("span", "said", "/" + note.said + "/"));
      tr.appendChild(term);

      var meaning = inTarget(
        el("td", "meaning" + (word.note ? " mine" : "")),
        word.note ? word.into : word.meaningInto || word.into
      );
      meaning.appendChild(el("span", "sense", word.note || word.meaning));
      if (word.note && word.meaning) meaning.title = "targum: " + word.meaning;
      rowNotes(word, meaning);
      tr.appendChild(meaning);

      // In how many texts it was met, inside sections the reader finished: a press that
      // lists them, each opening at the word (targum-internal#497).
      var met = metIn(word);
      var metCell = el("td", "met");
      if (met) metCell.appendChild(metButton(word, tn("lists.met.texts", met, "{n} text", "{n} texts")));
      tr.appendChild(metCell);

      // Its stage by name, on the ramp's colour (board WordsDesk's Status column).
      var status = el("td", "status");
      var staged = word.status !== null && word.status !== undefined;
      status.appendChild(el("i", staged ? "dot dot-" + word.status : "dot dot-none"));
      status.appendChild(el("span", "status-name", stageName(word.status)));
      if (met) {
        // On a phone the column folds under the word, and the same press with it.
        var metLine = el("span", "status-met", " · ");
        metLine.appendChild(metButton(word, tn("lists.met.in", met, "met in {n} text", "met in {n} texts")));
        status.appendChild(metLine);
      }
      tr.appendChild(status);

      // The five stages on the row itself (vocab.js `steps()`): a press here moves the
      // word without opening its card.
      var stage = el("td", "stage");
      stage.appendChild(
        window.TargumVocab.editor({
          status: word.status,
          onStatus: function (value) {
            restage(word, value);
            said();
          },
        })
      );
      // Known by ear (targum-internal#536): the card's toggle, on its own line under the
      // row's five stages, as it stands under the card's. In the stages' own cell rather
      // than a column of its own, which widened the table past the practice card beside
      // it at a desk (board WordsDesk); a thumb tall on a phone.
      stage.appendChild(
        window.TargumVocab.earButton(
          !!word.ear,
          function (on) {
            setEar(word, on);
            drawHead();
            // Under the filter a word un-marked leaves the list; elsewhere nothing moves.
            if (filter.ear) renderWords();
            if (onChanged) onChanged();
          },
          { compact: true, label: t("lists.ear.label", "Known by ear: {word}", { word: word.term }) }
        )
      );
      tr.appendChild(stage);

      // The row opens the word's card, as every list on these pages does (2026-09-18).
      opens(tr, wordCard(word));
      rowsBody.appendChild(tr);
      if (met && metOpen === word.lemma) rowsBody.appendChild(metRow(word));
    }
    // Nothing here is waiting for a row to take the keyboard, so the rows past the first
    // screenful may come a frame later (`laterRows`).
    // Only on the page's first draw of its rows (qa-claude on #1353): a later redraw, a
    // level pressed on row 150, drew 20 rows for a frame and the page jumped under the
    // reader's thumb. Every redraw after the first draws every row at once.
    var settled = firstDraw && !held && !metFocus && !metOpen;
    if (drawing.length) firstDraw = false;
    drawing.slice(0, settled ? FIRST_ROWS : drawing.length).forEach(drawRow);
    if (settled && drawing.length > FIRST_ROWS) laterRows(drawing.slice(FIRST_ROWS), drawRow);
    if (metFocus) {
      var lemma = metFocus;
      metFocus = "";
      var presses = rowsBody.querySelectorAll ? rowsBody.querySelectorAll(".met-open") : [];
      for (var p = 0; p < presses.length; p++) {
        // The one on show: the column's at a desk, the line under the word on a phone.
        if (presses[p].getAttribute("data-word") === lemma && presses[p].offsetParent !== null) {
          presses[p].focus();
          break;
        }
      }
    }

    var order = at("words-order");
    if (order) {
      order.textContent = !rows.length
        ? ""
        : facts.loaded
          ? t("lists.order.met", "Most met first")
          : t("lists.order.newest", "Newest first");
    }
    wordsEmpty.hidden = rows.length > 0;
    wordsEmpty.textContent = rows.length
      ? ""
      : search.value.trim()
        ? t("lists.no-match", "Nothing here matches that. Try another word or filter.")
        : entry.words.length
          ? t("lists.no-stage", "Nothing at that stage yet.")
          // Nothing at all, which is every new account: say what fills the list and
          // where, rather than naming a stage the reader has not met.
          : t("lists.no-words", "Nothing yet. Tap a word as you go and tell us how well you know it.");
    // A reader with no words at all is a press from where words are met (Your Words QA,
    // 2026-10-20; design.md §14, line 1: each state says what to do next).
    if (!rows.length && !entry.words.length && !search.value.trim()) {
      var go = el("a", "empty-go", t("lists.empty.find", "Find something to read"));
      go.href = keyed("/library");
      wordsEmpty.appendChild(document.createTextNode(" "));
      wordsEmpty.appendChild(go);
    }
    // Capped, there is no paging: the rest of the list is a page away, not a press away.
    moreButton.hidden = cap ? true : rows.length <= shown;
    if (!moreButton.hidden) {
      moreButton.textContent = t("lists.show-more", "Show {n} more", { n: Math.min(PAGE, rows.length - shown) });
    }
    seeAll("words-more", cap && rows.length > cap ? rows.length : 0);
  }

  /* --- phrases -------------------------------------------------------------- */

  function renderPhrases() {
    var host = at("phrase-list");
    var empty = at("phrases-empty");
    if (!host) return;
    host.textContent = "";
    var all = entry.phrases;
    var cap = limits.phrases || 0;
    var phrases = cap ? all.slice(0, cap) : all;
    at("phrases-title").textContent =
      t("yours.page.your-phrases", "Your Phrases") + (all.length ? " (" + all.length + ")" : "");
    seeAll("phrases-more", cap && all.length > cap ? all.length : 0);
    empty.hidden = all.length > 0;
    // And the press Your Words offers over nothing (targum-internal#725, P2 11).
    if (!all.length && !empty.querySelector(".empty-go")) {
      var go = el("a", "empty-go", t("lists.empty.find", "Find something to read"));
      go.href = keyed("/library");
      empty.appendChild(document.createTextNode(" "));
      empty.appendChild(go);
    }
    if (!phrases.length) return;

    // Grouped by the text they came from, which is the only place they mean anything.
    var byText = {};
    var order = [];
    // The same words kept twice in one text are one phrase to read (2026-09-14): a phrase
    // saved in three places listed "האנטישמיות שבימינו" three times over. The first stands
    // for the rest.
    var seenTerm = {};
    phrases.forEach(function (phrase) {
      if (!byText[phrase.title]) {
        byText[phrase.title] = [];
        order.push(phrase.title);
      }
      var said = phrase.title + "\u0000" + String(phrase.term || "").trim();
      if (seenTerm[said]) return;
      seenTerm[said] = true;
      byText[phrase.title].push(phrase);
    });

    order.forEach(function (title) {
      var group = el("div", "text-group");
      var heading = el("h3", null, title);
      heading.setAttribute("dir", "auto");
      if (/[\u0590-\u05FF]/.test(title)) heading.setAttribute("lang", "he");
      group.appendChild(heading);
      var list = el("ol");
      byText[title].forEach(function (phrase) {
        var item = el("li");
        var bdi = el("bdi", "term", phrase.term);
        bdi.setAttribute("lang", code);
        item.appendChild(bdi);
        item.appendChild(window.TargumVocab.copyButton(phrase.term, {}));
        var reading = phrase.note || phrase.meaning;
        var line = null;
        if (reading) {
          line = inTarget(
            el("span", "reading" + (phrase.note ? " mine" : ""), reading),
            phrase.into
          );
          if (phrase.note && phrase.meaning) line.title = "targum: " + phrase.meaning;
          item.appendChild(line);
        }
        opens(item, phraseCard(phrase));
        list.appendChild(item);
      });
      group.appendChild(list);
      host.appendChild(group);
    });
  }

  /* --- exports ---------------------------------------------------------------
   *
   * An export is the account's, not the browser's: it needs somewhere to have come
   * from, and a file assembled out of whatever happens to be in this browser is a
   * subset with no sign that anything is missing. Signed out the two buttons are not
   * there at all — an offer that cannot be met is worse than no offer.
   */

  /* A spreadsheet runs a cell that opens with =, +, - or @ as a formula, so an export
     is a way to hand somebody a file that does something when they open it. The leading
     apostrophe is what marks the rest as text; it is visible, which is the price of the
     file being inert. Everything else is left exactly as the reader wrote it. */
  function csvCell(value) {
    var text = value === undefined || value === null ? "" : String(value);
    if (/^[=+\-@\t\r]/.test(text)) text = "'" + text;
    return /[",\n]/.test(text) ? '"' + text.replace(/"/g, '""') + '"' : text;
  }

  function saveFile(name, text, mime) {
    var blob = text instanceof Blob ? text : new Blob([text], { type: mime });
    var url = URL.createObjectURL(blob);
    var link = el("a");
    link.href = url;
    link.download = name;
    document.body.appendChild(link);
    link.click();
    document.body.removeChild(link);
    setTimeout(function () {
      URL.revokeObjectURL(url);
    }, 1000);
  }

  function download(name, header, rows) {
    // A byte order mark, so a spreadsheet opens Hebrew and Russian as UTF-8. Spelled
    // as an escape rather than typed: the character itself is invisible in the source,
    // and anything that strips it takes the Hebrew with it.
    var csv =
      "\ufeff" +
      [header]
        .concat(rows)
        .map(function (row) {
          return row.map(csvCell).join(",");
        })
        .join("\n");
    saveFile(name, csv, "text/csv;charset=utf-8");
  }

  /* --- anki --------------------------------------------------------------------
   *
   * A deck of the words on screen, in the tab-separated shape Anki imports natively
   * (targum-internal#103). Not an .apkg: that is a zipped SQLite database, it would be
   * the only binary this page has ever written, and it buys nothing a reader can see —
   * Anki reads this file with the deck already named and the notetype already chosen.
   *
   * Why offer it at all, when the card it sits on exists because "anki requires
   * bookkeeping and discipline that I lack". Because the objection is to *running* an
   * SRS, not to owning the rows. A reader who keeps their vocabulary here should be able
   * to walk out with it in the format the rest of the world uses, and a list you cannot
   * leave with is a list you are being held by. The fold above is the argument for
   * staying; this is the door, and the door being open is part of the argument.
   *
   * The header lines are Anki 2.1.55 and later. An older Anki shows them as a first card
   * to delete, which is a worse first run than it could be and better than a file it
   * refuses.
   */

  /* Tabs and newlines are the format, so a cell carrying either would silently become
     two cells or two notes. They are collapsed to spaces rather than escaped: a reader's
     own note is prose, and prose that lost a line break is still readable where a note
     split across two cards is not. A leading quote is the one thing Anki reads as
     structure, so a cell that starts with one is quoted properly.

     No `csvCell` guard here, deliberately: Anki runs no formulas, and an apostrophe
     glued to the front of a Hebrew word would sit on the face of the card for good. */
  function ankiCell(value) {
    var text = value === undefined || value === null ? "" : String(value);
    text = text.replace(/[\t\r\n]+/g, " ");
    return text.charAt(0) === '"' ? '"' + text.replace(/"/g, '""') + '"' : text;
  }

  /* The deck with each word's sound (targum-internal#496; design.md §12, "The Anki deck
     carries each word's sound", 2026-10-21): an `.apkg` the server builds, since a text
     file cannot carry media into Anki. The rows on screen go up as they would have gone
     into the text file; the server makes a sound for each word that has none yet, up to
     five thousand, and the page says how far it has got until the file comes back. Where
     the server cannot, the deck comes as the text file it always was, without sound. */
  var making = null;

  /* What the export asks for. The words are the account's own (qa on #854): the page says
     only which stages it shows, and the back of each card as it draws it, by lemma. */
  function ankiAsk(deck) {
    var stages = {};
    var backs = {};
    visibleWords().forEach(function (word) {
      // A word known by ear alone has no stage to ask for; its lemma is enough (#536).
      if (word.status !== null && word.status !== undefined) stages[word.status] = true;
      backs[word.lemma] = [word.meaning, word.note, word.lemma !== word.term ? word.lemma : ""]
        .filter(function (part) {
          return !!part;
        })
        .join(" \u00b7 ");
    });
    return {
      language: code,
      deck: deck,
      statuses: Object.keys(stages).map(Number),
      // The words on screen, search and filters and all: the deck is what the reader
      // sees, kept by the server to the words the account saves (qa on #854).
      lemmas: Object.keys(backs),
      backs: backs,
    };
  }

  function ankiSaid(text) {
    var line = at("export-said");
    if (!line) return;
    line.hidden = !text;
    line.textContent = text || "";
  }

  function exportAnki() {
    if (making) return;
    var key = window.TARGUM_KEY || "";
    var head = { "Content-Type": "application/json" };
    if (key) head["X-Targum-Key"] = key;
    if (typeof fetch !== "function") return exportAnkiText();
    var deck = "targum " + named(languages, code);
    var button = at("export-anki");
    if (button) button.disabled = true;
    making = { deck: deck };
    ankiSaid(t("lists.anki.starting", "We're making your deck."));
    function done(text) {
      making = null;
      if (button) button.disabled = false;
      ankiSaid(text);
    }
    function failed() {
      // The deck still comes, as the text file it always was.
      exportAnkiText();
      // Offline said as offline (targum-internal#725, P2 5): "just now" read as ours.
      var offline = typeof navigator !== "undefined" && navigator.onLine === false;
      done(
        offline
          ? t("lists.anki.offline", "You're offline, so the deck has no sounds. Export again when you're back online to add them.")
          : t("lists.anki.without-sound", "We couldn't add the sounds just now, so the deck has none.")
      );
    }
    function fetchDeck(id, said) {
      fetch(keyed("/account/anki/deck?id=" + encodeURIComponent(id)), { headers: head })
        .then(function (response) {
          if (!response.ok) throw new Error("no deck");
          return response.blob();
        })
        .then(function (blob) {
          saveFile(deck + " words.apkg", blob, "application/octet-stream");
          // Why words came out silent, said plainly where the server says (qa on #854).
          var why = said.capped
            ? " " + t("lists.anki.capped", "You've used this month's sounds for decks, so the rest have none.")
            : said.refused
              ? " " + t("lists.anki.refused", "We couldn't make new sounds for them just now.")
              : said.stopped
                ? " " + t("lists.anki.stopped", "We stopped at the sounds we'd set aside for this deck, so the rest have none.")
                : "";
          done(
            (said.silent
              ? tn(
                  "lists.anki.ready-some-silent",
                  said.silent,
                  "Your deck is ready. {n} word has no sound.",
                  "Your deck is ready. {n} words have no sound."
                )
              : t("lists.anki.ready", "Your deck is ready, with a sound for every word.")) + (said.silent ? why : "")
          );
        })
        .catch(failed);
    }
    function ask(id) {
      fetch(keyed("/account/anki?id=" + encodeURIComponent(id)), { headers: head })
        .then(function (response) {
          if (!response.ok) throw new Error("gone");
          return response.json();
        })
        .then(function (said) {
          if (said.state === "ready") return fetchDeck(id, said);
          if (said.state !== "making") return failed();
          if (said.making) {
            ankiSaid(
              t("lists.anki.making", "Making the sounds: {made} of {total} words. Keep this page open.", {
                made: said.made,
                total: said.making,
              })
            );
          }
          setTimeout(function () {
            ask(id);
          }, 2000);
        })
        .catch(failed);
    }
    fetch(keyed("/account/anki"), {
      method: "POST",
      headers: head,
      body: JSON.stringify(ankiAsk(deck)),
    })
      .then(function (response) {
        // A refusal with a sentence (nothing saved here to put in a deck) is said as it
        // is, not as "We couldn't add the sounds".
        if (response.status === 400) {
          return response.json().then(function (said) {
            making = null;
            if (button) button.disabled = false;
            ankiSaid((said && said.error) || "");
            return null;
          });
        }
        if (!response.ok) throw new Error("refused");
        return response.json();
      })
      .then(function (said) {
        if (said === null) return;
        if (!said || !said.id) throw new Error("no id");
        ask(said.id);
      })
      .catch(failed);
  }

  function exportAnkiText() {
    var deck = "targum " + named(languages, code);
    /* Three fields, and the third declared as tags so Anki's own Basic notetype takes
       the file without the reader configuring anything. `html:false` because every one
       of these strings is the reader's, and a meaning they wrote containing < should
       read as < on the card. */
    var lines = [
      "#separator:tab",
      "#html:false",
      "#notetype:Basic",
      "#deck:" + deck,
      "#tags column:3",
    ];
    visibleWords().forEach(function (word) {
      /* The back is the meaning, then what the reader wrote themselves, then the
         dictionary form when it is not already the face of the card. Their own note
         comes before the dictionary form because it is the part they will recognise. */
      var back = [word.meaning, word.note, word.lemma !== word.term ? word.lemma : ""]
        .filter(function (part) {
          return !!part;
        })
        .join(" \u00b7 ");
      /* Hierarchical, so the whole import is one collapsible branch in Anki's sidebar
         and a reader who exports twice can tell the halves apart. The level is the
         number, not its name: the names are translated and a tag that changes with the
         interface language would split one deck across five tags. */
      var tags = ["targum", "targum::" + code];
      // No `level-null` for a word known by ear alone, and `targum::ear` on every word
      // known by ear (targum-internal#536, D7).
      if (word.status !== null && word.status !== undefined) tags.push("targum::level-" + word.status);
      if (word.ear) tags.push("targum::ear");
      lines.push([word.term, back, tags.join(" ")].map(ankiCell).join("\t"));
    });
    // No byte order mark: Anki reads UTF-8, and a BOM would land inside the first
    // field of the first note rather than being eaten as encoding.
    saveFile(deck + " words.txt", lines.join("\n") + "\n", "text/plain;charset=utf-8");
  }

  var languages = {};

  function exportWords() {
    // What the filter is showing, so what you exported is what you were looking at.
    download(
      "targum " + named(languages, code) + " words.csv",
      // The columns in the reader's language, like the page (targum-internal#287).
      [
        t("lists.csv.word", "word"),
        t("lists.csv.dictionary-form", "dictionary form"),
        t("lists.csv.how-common", "how common"),
        t("lists.csv.how-well", "how well"),
        t("lists.csv.meaning", "meaning"),
        t("lists.csv.your-meaning", "your meaning"),
        t("lists.csv.kept", "kept"),
        t("lists.csv.by-ear", "known by ear"),
      ],
      visibleWords().map(function (word) {
        return [
          word.term,
          word.lemma,
          word.band || "",
          (STATUS[word.status] || {}).name || "",
          word.meaning,
          word.note || "",
          word.at > EARLIEST ? new Date(word.at).toISOString().slice(0, 10) : "",
          // Yes or blank, and no date, as "kept" keeps none of its own (#536).
          word.ear ? t("lists.csv.yes", "yes") : "",
        ];
      })
    );
  }

  function exportPhrases() {
    download(
      "targum " + named(languages, code) + " phrases.csv",
      [
        t("lists.csv.phrase", "phrase"),
        t("lists.csv.reading", "reading"),
        t("lists.csv.your-reading", "your reading"),
        t("lists.csv.how-well", "how well"),
        t("lists.csv.from", "from"),
      ],
      entry.phrases.map(function (phrase) {
        return [
          phrase.term,
          phrase.meaning,
          phrase.note || "",
          (STATUS[phrase.status] || {}).name || "",
          phrase.title,
        ];
      })
    );
  }

  /** Show the export buttons, or do not. Called again whenever sync resolves. */
  /* And not over an empty list (Your Words QA, 2026-10-20): a new reader was offered an
     Anki deck of nothing. Remembered, so a redraw in another language asks again. */
  var exportable = false;
  function offerExports(signedIn) {
    exportable = !!signedIn;
    var have = {
      "export-words": entry.words.length,
      "export-anki": entry.words.length,
      "export-phrases": entry.phrases.length,
    };
    Object.keys(have).forEach(function (id) {
      var button = at(id);
      if (button) button.hidden = !exportable || !have[id];
    });
    // Send to Anki follows the same rule, and a desk's (`anki-send.js`).
    if (window.TargumAnkiSend) window.TargumAnkiSend.offer(exportable && entry.words.length > 0);
  }

  /* --- what the page calls --------------------------------------------------- */

  /* Which stage the word table shows, as tabs (board WordsDesk; design.md §12, "Your
     Words is one table and a practice card", 2026-10-09). To work on is steps 1 to 3
     together and is where the page opens; each step, known, and everything follow, and
     then Met often, which keeps to the words met in two texts or more and is drawn only
     once the server has said how often. The step names are the control's own (`vocab.js`
     `steps()`), so a tab and a segment never call one stage two things. The choice is
     this browser's to remember. */
  var STAGE_CHOSEN = "targum:words-stage";

  function stages() {
    return [
      ["learning", t("lists.stage.work", "To work on")],
      ["1", t("vocab.step.1", "New to you")],
      ["2", t("vocab.step.2", "Still learning")],
      ["3", t("vocab.step.3", "Almost known")],
      [String(KNOWN), t("vocab.step.known.title", "Known")],
      ["all", t("lists.stage.all", "All")],
    ];
  }

  var drawStageTabs = function () {};

  function mountStages(host) {
    var chosen = { value: "learning", often: false, ear: false };
    if (!host) return chosen;
    // Your Progress's Known by ear row opens the list with the filter on, across every
    // stage (`/words?ear=1`, targum-internal#536).
    try {
      if (/[?&]ear=1(&|$)/.test(location.search || "")) {
        chosen.ear = true;
        chosen.value = "all";
      }
    } catch (e) {}
    try {
      var kept = localStorage.getItem(STAGE_CHOSEN);
      stages().forEach(function (pair) {
        if (pair[0] === kept) chosen.value = kept;
      });
      if (kept === String(IGNORED)) chosen.value = kept;
      if (chosen.ear) chosen.value = "all";
    } catch (e) {}
    function tab(value, label, on, press) {
      var button = el("button", "tab", label);
      button.type = "button";
      button.setAttribute("data-stage", value);
      button.setAttribute("aria-pressed", on ? "true" : "false");
      button.addEventListener("click", press);
      host.appendChild(button);
      return button;
    }
    function choose(value) {
      chosen.value = value;
      try {
        localStorage.setItem(STAGE_CHOSEN, value);
      } catch (e) {}
      letGo();
      shown = PAGE;
      drawStageTabs();
      renderWords();
    }
    drawStageTabs = function () {
      host.textContent = "";
      // Stages of nothing are not a choice to offer a reader with no words yet.
      host.hidden = !entry.words.length;
      stages().forEach(function (pair) {
        tab(pair[0], pair[1], chosen.value === pair[0], function () {
          choose(pair[0]);
        });
      });
      // Ignored, after All (QA 2026-10-11, decision D6): the words taken off the list,
      // where one is found again and put back by pressing a stage. Drawn once there is
      // one, and kept while it is the tab you are on, so putting the last one back does
      // not take the tab away from under you.
      var ignored = String(IGNORED);
      var any = entry.words.some(function (word) {
        return word.status === IGNORED;
      });
      if (any || chosen.value === ignored) {
        tab(ignored, t("lists.stage.ignored", "Ignored"), chosen.value === ignored, function () {
          choose(ignored);
        }).classList.add("tab-ignored");
      }
      // Met often is a cut across the stages rather than a stage of its own, so it is
      // pressed on and off and stands apart from them.
      var met = entry.words.some(function (word) {
        return metIn(word) >= facts.often;
      });
      if (facts.loaded && met) {
        tab("often", t("lists.stage.often", "Met often"), chosen.often, function () {
          chosen.often = !chosen.often;
          shown = PAGE;
          drawStageTabs();
          renderWords();
        }).classList.add("tab-often");
      } else {
        chosen.often = false;
      }
      // Known by ear, the same kind of cut (targum-internal#536): on and off, beside Met
      // often and drawn the same way. Drawn once a word is known by ear, or while it is on.
      var ear = entry.words.some(function (word) {
        return !!word.ear;
      });
      if (ear || chosen.ear) {
        tab("ear", t("lists.stage.ear", "Known by ear"), chosen.ear, function () {
          chosen.ear = !chosen.ear;
          shown = PAGE;
          drawStageTabs();
          renderWords();
        }).classList.add("tab-often", "tab-ear");
      }
    };
    drawStageTabs();
    return chosen;
  }

  /* What the list adds up to in this language, under the way back to Your Progress, and
     the count on each tab. Aramaic says its list is its own: its words are kept apart from
     Hebrew's even where the spelling is shared (2026-09-15). */
  function drawHead() {
    var summary = at("words-summary");
    var sums = charts.totals(entry);
    function grouped(n) {
      return { n: String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ",") };
    }
    // Your Phrases says what it holds (targum-internal#725, P2 11): its head summed the
    // words, "28 on your list · 8 known", over a list of phrases.
    if (summary && !at("word-rows") && at("phrase-list")) {
      summary.textContent = tn(
        "lists.head.phrases",
        sums.phrases,
        "{n} phrase saved",
        "{n} phrases saved",
        grouped(sums.phrases)
      );
    } else if (summary) {
      var parts = [
        code === "arc"
          ? tn(
              "lists.head.on-list-arc",
              sums.saved,
              "{n} on your Aramaic list, kept apart from your Hebrew one",
              "{n} on your Aramaic list, kept apart from your Hebrew one",
              grouped(sums.saved)
            )
          : tn("lists.head.on-list", sums.saved, "{n} on your list", "{n} on your list", grouped(sums.saved)),
        tn("lists.head.known", sums.known, "{n} known", "{n} known", grouped(sums.known)),
      ];
      if (sums.learned) {
        parts.push(
          tn("lists.head.learned", sums.learned, "{n} learned on targum", "{n} learned on targum", grouped(sums.learned))
        );
      }
      // Known by ear on the end of the same line, once a word is (targum-internal#536;
      // design's §14 pass on #1243: a second counts line under the tabs said "known" twice).
      if (sums.ear) {
        parts.push(tn("lists.head.ear", sums.ear, "{n} known by ear", "{n} known by ear", grouped(sums.ear)));
      }
      summary.textContent = parts.join(" · ");
    }
    // How to make a first ear mark, said only while there is none (David, 2026-11-18): it
    // stood under Your Progress's totals, away from the words it is about. Once a word is
    // known by ear, the count on the head line above says it.
    var tip = at("words-ear-tip");
    if (tip) {
      tip.textContent = sums.ear
        ? ""
        : t(
            "lists.ear.tip",
            "Know a word when you hear it but not when you read it? Open the word and press {press}.",
            { press: t("vocab.ear", "Known by ear") }
          );
      tip.hidden = !!sums.ear;
    }
    // Grouped as the head groups them: "4,560 on your list" over a tab that said 4560.
    if (at("count-words")) at("count-words").textContent = grouped(sums.saved).n;
    phrasesSaved = sums.phrases;
    drawPhraseCount();
  }

  /* The Phrases tab counts what the phrases list shows: the phrases saved and this
     language's corrected lines (targum-internal#716, P2 20). It read only the saved
     ones, so a reader with three corrections and no phrase saw "Phrases 0" over a list
     of three. Drawn again when the record arrives, since it is asked for after the
     lists. */
  var phrasesSaved = 0;
  function drawPhraseCount() {
    var count = at("count-phrases");
    if (!count) return;
    var n = phrasesSaved + correctedHere().length;
    count.textContent = String(n).replace(/\B(?=(\d{3})+(?!\d))/g, ",");
  }

  function mount(options) {
    languages = (options && options.languages) || {};
    onChanged = (options && options.onChanged) || null;

    // A page may carry one list rather than both — the whole point of the two pages this
    // also runs — so everything here is wired only if it is there.
    search = at("search");
    filter = mountStages(at("stage-chips"));
    rowsBody = at("word-rows");
    moreButton = at("more");
    wordsEmpty = at("words-empty");

    if (moreButton) {
      moreButton.onclick = function () {
        shown += PAGE;
        renderWords();
      };
    }
    if (search) {
      search.oninput = function () {
        shown = PAGE;
        renderWords();
      };
    }
    if (at("export-words")) at("export-words").onclick = exportWords;
    if (at("export-anki")) at("export-anki").onclick = exportAnki;
    if (at("export-phrases")) at("export-phrases").onclick = exportPhrases;
    offerExports(false);
  }

  /** Draw both lists for one language. */
  /* Which language the meanings on this page are written in.
   *
   * Only ever drawn for somebody who has meanings in more than one — a reader who has
   * only ever read into English is not asked a question with one answer. Picking one
   * remembers it and redraws, and `TargumCharts.meaningLanguage` is what turns the
   * remembered choice back into the language the page shows.
   */
  function offerMeaningLanguages(source, chosen, onPick) {
    var host = document.getElementById("meaning-langs");
    if (!host) return;
    var have = charts.targets(source).map(function (one) {
      return one.code;
    });
    var names = window.TARGUM_LANGUAGES || {};
    lang.switcher(host, have, names, chosen, onPick, {
      label: t("yours.page.translations-in", "Translations in"),
      // Never "experimental": that is a claim about a language you are learning, and
      // these are the languages you already have.
      tag: function () {
        return false;
      },
    });
  }

  function draw(which, store, ceilings) {
    var was = code;
    code = which;
    entry = store || { words: [], phrases: [] };
    limits = ceilings || {};
    shown = PAGE;
    /* What the server said is about one language's list, and so is where the practice
       card stands: another language starts without either until its answer comes. A
       redraw in the same language — a word marked, which calls back to the page — keeps
       both, so the card does not jump under the hand. */
    if (code !== was) {
      facts = { loaded: false, met: {}, often: 2, practise: [], notes: {} };
      practising = { at: 0, shown: false };
      // Hebrew and Aramaic share spellings: one language's texts are not another's.
      metOpen = "";
      metSaid = {};
      letGo();
      // A card is about a word in one language; another language's lists close it.
      closeCard();
    }
    offerMeaningLanguages(which, meaningIn(), function (into) {
      lang.into(into);
      if (redrawing) redrawing(into);
    });
    drawHead();
    offerExports(exportable);
    drawStageTabs();
    renderRecord();
    renderWords();
    renderPractise();
    renderPhrases();
  }

  // What the rows on the page are in, taken from the rows themselves: `collect` stamps
  // each one, so this cannot disagree with what is drawn.
  function meaningIn() {
    var rows = (entry.words || []).concat(entry.phrases || []);
    for (var n = 0; n < rows.length; n++) if (rows[n].into) return rows[n].into;
    return "";
  }

  // What to call when the reader picks another language. The page owns redrawing, since
  // only it knows where its store comes from.
  var redrawing = null;

  window.TargumLists = {
    /* The lines that came back changed, handed in by the page that fetched them
       (targum-internal#290): the queue, oldest first, without the lines already known —
       the ones in the record on Your Phrases that still carry "I know this". */
    rewrote: function (rows) {
      rewrote = rows || [];
      renderRecord();
    },
    /* What `/account/words` said about this language's list (see `facts`). An answer
       for a language no longer shown is dropped. */
    facts: function (language, answer) {
      if (language !== code || !answer || !answer.signedIn) return;
      facts = {
        loaded: true,
        met: answer.met || {},
        often: answer.often || 2,
        practise: answer.practise || [],
        notes: answer.notes || {},
      };
      drawStageTabs();
      renderWords();
      renderPractise();
    },
    /* Every line, known ones too, for the record on the phrases list. */
    record: function (rows) {
      corrected = rows || [];
      renderRecord();
      drawPhraseCount();
    },
    mount: mount,
    draw: draw,
    // The ledger changed under this list — a page of common words marked known
    // (`claim.js`, targum-internal#245) — so the count above and the rows here redraw.
    changed: function () {
      if (onChanged) onChanged();
      else draw(code, entry, limits);
    },
    onMeaningLanguage: function (fn) {
      redrawing = fn;
    },
    openWord: openWord,
    offerExports: offerExports,
    /* What Send to Anki needs of the list on show: the language, its name, and the
       deck the `.apkg` names, so sent cards sit beside imported ones. */
    ankiContext: function () {
      return { code: code, name: named(languages, code), deck: "targum " + named(languages, code) };
    },
  };
})();
