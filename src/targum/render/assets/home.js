/* Home — Your targums, led by Continue (design.md §12, "Home is Your targums, and
 * Continue leads it", 2026-10-08).
 *
 * What this file draws is the head of the page: Continue, the one text to try next, and
 * the way to upload. The shelf under it is `yours.js`, which drew Your targums before it
 * was home and still does.
 *
 * Continue is the last few texts the reader opened or uploaded and has not finished,
 * newest first, each picking up exactly where they stopped. "Where" is `Store.places` (targum-internal#430):
 * the part, the sentence and the second of its recording, on the account and so on every
 * device, and in this browser (`targum:places`) for somebody signed out. A text still
 * being built is a card too, and a followed series' newest instalment leads, once.
 *
 * Nothing here spends. The suggestion is a link: building it is pressed for on the
 * page it opens, as it is everywhere else.
 */
(function () {
  "use strict";

  var words = window.TargumStrings;
  var t = words.t;
  var tn = words.tn;

  // `/account/me`, asked once for the whole page and shared: `keep.js` (targum-internal#484).
  function meOnce(address, options) {
    return window.targumMe ? window.targumMe(address, options) : fetch(address, options);
  }

  var key = window.TARGUM_KEY;
  function keyed(path) {
    if (!key) return path;
    var parts = String(path).split("#");
    return (
      parts[0] +
      (parts[0].indexOf("?") < 0 ? "?" : "&") +
      "k=" +
      encodeURIComponent(key) +
      (parts[1] ? "#" + parts[1] : "")
    );
  }
  function keyHeaders(extra) {
    var head = extra || {};
    if (key) head["X-Targum-Key"] = key;
    return head;
  }
  /* What the page's head already asked for, by address, each taken once
     (`home-early.js`, targum-internal#555). */
  var askedEarly = window.TARGUM_HOME_ASKED || {};
  function ask(path) {
    var early = askedEarly[path];
    delete askedEarly[path];
    var sent =
      early ||
      (path === "/account/me" ? meOnce : fetch)(keyed(path), {
        credentials: "same-origin",
        headers: keyHeaders({ "Content-Type": "application/json" }),
      });
    return sent.then(function (response) {
      if (!response.ok) throw new Error(String(response.status));
      return response.json();
    });
  }

  /* The same ask, with a body: what home has finished goes in it rather than in the
     address, which a long record outgrew (qa on targum#958). */
  function askWith(path, body) {
    return fetch(keyed(path), {
      method: "POST",
      credentials: "same-origin",
      headers: keyHeaders({ "Content-Type": "application/json" }),
      body: JSON.stringify(body),
    }).then(function (response) {
      if (!response.ok) throw new Error(String(response.status));
      return response.json();
    });
  }

  function el(tag, className, text) {
    var node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }

  function stored(name) {
    try {
      return JSON.parse(localStorage.getItem(name) || "{}") || {};
    } catch (e) {
      return {};
    }
  }

  var shelf = window.TargumShelf;
  var covers = window.TargumCovers;
  var lang = window.TargumLang;

  //: How many cards Continue holds. A phone shows the first two (`home.css`).
  var CONTINUE_AT_MOST = 4;
  //: How long since the reader last moved a place before home says welcome back
  //: (design.md §12, "Home says welcome back after a week away", 2026-10-09).
  var AWAY_MS = 7 * 24 * 60 * 60 * 1000;
  var PLACES = "targum:places";
  //: Set by the arrival for this visit once it is over, so home does not send the reader
  //: straight back to it (`arrival.js`).
  var ARRIVAL_OVER = "targum:arrival-over";

  /* --- what a text is, in a word ---------------------------------------------------- */

  // The verb follows the medium (design.md §6, targum-internal#337).
  function mediumOf(reader) {
    if (reader && reader.video) return "watch";
    return reader && reader.heard ? "listen" : "read";
  }

  // What a text is in one word: the shelf's own, so a card and a row say the same.
  function kindWord(reader) {
    return shelf.kind(reader);
  }

  function partsOf(reader) {
    return (reader.chapters && reader.chapters.length) || reader.sections || 1;
  }

  /* One noun for a text's parts, from one field, on every line that names them: a book's
     are chapters, and an article's, a recording's or a video's are parts. The tag said
     "Article · part 1 of 4" over "Pick up at chapter 1" (#695). */
  var PARTED_KINDS = ["article", "dialogue", "talk"];
  function chaptered(reader) {
    return (
      !!(reader && reader.chapters && reader.chapters.length) &&
      mediumOf(reader) === "read" &&
      PARTED_KINDS.indexOf(String(reader.kind || "")) < 0
    );
  }

  /* A name drawn from data (a show, who presents it, who makes it, an outlet) in its own
     isolate, and in the language of its letters where they are Hebrew's or Russian's:
     the name's lang is what picks its face and its line breaking (design.md §14, line 3;
     #695). */
  function nameIn(node, text, language) {
    node.setAttribute("dir", "auto");
    var said = String(text || "");
    var code = shelf.base(language || "");
    if (/[\u0590-\u05FF]/.test(said)) node.setAttribute("lang", ["he", "yi", "arc"].indexOf(code) >= 0 ? code : "he");
    else if (/[\u0400-\u04FF]/.test(said)) node.setAttribute("lang", "ru");
    return node;
  }

  /* A page's title without its site's name after it, for a text built before the build
     learned to leave it off (`ingest.url.without_site`, 2026-11-04): Continue said
     "… – ויקיחדשות" where the Library says the headline (#695). Only these names: a
     title that merely ends in a dash and a word is left as it is. */
  var SITE_NAMES = ["ויקיחדשות", "ויקיפדיה", "Wikinews", "Wikipedia", "Викиновости", "Википедия"];
  // What a card calls a text: the catalogue's name for it, in the page's language,
  // where the shelf names it — "Rabbi Akiva and his wife (Ketubot 62b:15–63a:1)" rather
  // than the citation the copy was built under (targum-internal#777); else its own title.
  function cardName(reader) {
    var ui = (document.documentElement.lang || "en").split("-")[0];
    var named = (reader.named && reader.named[ui]) || reader.english || "";
    return named
      ? { text: named, lang: reader.named && reader.named[ui] ? ui : "en" }
      : { text: withoutSite(reader.title), lang: reader.language };
  }

  function withoutSite(title) {
    var said = String(title || "");
    for (var n = 0; n < SITE_NAMES.length; n++) {
      var found = new RegExp("\\s+[-\u2013\u2014|\u00b7]\\s+" + SITE_NAMES[n] + "\\s*$").exec(said);
      if (found && found.index > 0) return said.slice(0, found.index);
    }
    return said;
  }

  // The share of a text's parts the reader has finished, 0 to 1, off `targum:docs`.
  function progress(reader, docs) {
    var record = reader.document ? docs[reader.document] : null;
    if (!record) return 0;
    var total = partsOf(reader);
    if (record.sections && typeof record.sections === "object") {
      var done = 0;
      Object.keys(record.sections).forEach(function (part) {
        if (record.sections[part]) done += 1;
      });
      return Math.min(1, done / total);
    }
    return record.done ? 1 : 0;
  }

  function clock(seconds) {
    var whole = Math.max(0, Math.floor(seconds));
    var m = Math.floor(whole / 60);
    var s = whole % 60;
    return m + ":" + (s < 10 ? "0" : "") + s;
  }

  // Which part a place is in, counted from one: a book's chapter by its number, a long
  // text's section as the reader numbers it.
  function partNumber(reader, place) {
    var section = String((place && place.section) || "");
    if (!section) return 0;
    var chapters = reader.chapters || [];
    for (var i = 0; i < chapters.length; i++) {
      if (String(chapters[i].number) === section) return i + 1;
    }
    return /^\d+$/.test(section) ? Number(section) : 0;
  }

  /* Where a card picks up: the place, unless the part it is in has been finished, and
     then the next part not finished (QA, 2026-10-12: "Pick up at chapter 1" under the
     line that said chapter 1 was finished). A finish writes no place of its own — the
     place is where the reader was when they pressed Done — so the record of finished
     parts is what says the place is behind them. Answers `{ n, path }`, `n` counted from
     one, or null where the place stands. */
  function nextUnfinished(reader, place, docs) {
    if (!reader || !place || !place.section) return null;
    var record = (reader.document && docs && docs[reader.document]) || null;
    var finished = (record && record.sections) || {};
    if (!finished[place.section]) return null;
    var chapters = reader.chapters || [];
    if (chapters.length) {
      var from = partNumber(reader, place);
      if (!from) return null;
      for (var i = from; i < chapters.length; i++) {
        var chapter = chapters[i] || {};
        if (finished[String(chapter.number)]) continue;
        if (!chapter.ready || !chapter.file) return null;
        var path = String(place.path || "");
        var cut = path.lastIndexOf("/");
        return { n: i + 1, path: cut >= 0 ? path.slice(0, cut + 1) + chapter.file : "" };
      }
      return null;
    }
    // A long text's parts, numbered as its pages are: `sec-0003.html`.
    var number = /^\d+$/.test(place.section) ? Number(place.section) : 0;
    var page = /^(.*\/sec-)(\d+)(\.html)$/.exec(String(place.path || ""));
    if (!number || !page) return null;
    var total = partsOf(reader);
    for (var n = number + 1; n <= total; n++) {
      if (finished[String(n)]) continue;
      var digits = String(n);
      while (digits.length < page[2].length) digits = "0" + digits;
      return { n: n, path: page[1] + digits + page[3] };
    }
    return null;
  }

  /* --- where the reader left off ----------------------------------------------------- */

  /* The account's places and this browser's, newest per text. A place the account has and
     this browser does not is kept here too, as the contents page keeps it
     (targum-internal#430): the reader puts the reader back on its sentence and its second
     from this browser's copy, so a card that opens a part must find it here. */
  function mergePlaces(theirs) {
    var all = stored(PLACES);
    var touched = false;
    (theirs || []).forEach(function (row) {
      if (!row || !row.hash || !row.section) return;
      var mine = all[row.hash];
      if (mine && Number(mine.at || 0) >= Number(row.at || 0)) {
        // This browser's place is newer, and it carries no title: the reader writes the
        // part and the sentence, never the name. The account's row does, and a text that
        // is not on the shelf — a Torah portion, a daily page — is named by nothing else.
        if (!mine.title && row.title) {
          mine.title = row.title;
          mine.language = mine.language || row.language || "";
          touched = true;
        }
        return;
      }
      all[row.hash] = {
        section: String(row.section),
        path: row.path || "",
        segment: row.segment || "",
        seconds: Number(row.seconds || 0),
        at: Number(row.at || 0),
        title: row.title || "",
        language: row.language || "",
      };
      touched = true;
    });
    if (touched) {
      try {
        window.targumKeep(PLACES, JSON.stringify(all));
      } catch (e) {}
    }
    // And this browser's own record of the text, which the reader names as it opens:
    // a portion read on this browser and not yet synced is still a card to come back to
    // (QA, 2026-10-12: a finished Noach was on no card, though home said it was finished).
    var docs = stored("targum:docs");
    return Object.keys(all)
      .map(function (hash) {
        var place = all[hash] || {};
        var doc = docs[hash] || {};
        return {
          hash: hash,
          section: String(place.section || ""),
          path: place.path || "",
          seconds: Number(place.seconds || 0),
          at: Number(place.at || 0),
          title: place.title || doc.title || "",
          language: place.language || doc.language || "",
        };
      })
      .sort(function (a, b) {
        return b.at - a.at;
      });
  }

  //: How many of the account's places are asked for: the shelf's twenty (`yours.js`), the
  //: same question, so it is asked once and both read the answer (targum-internal#484).
  var PLACES_ASKED = 20;
  function accountPlaces() {
    return ask("/account/places?limit=" + PLACES_ASKED)
      .then(function (answer) {
        return (answer && answer.places) || [];
      })
      .catch(function () {
        // Signed out, or the box went away: this browser's own places are all there is.
        return [];
      });
  }

  /* --- Continue ------------------------------------------------------------------------ */

  /* Whether the reader has finished a text, as the shelf's row says Finished
     (`TargumShelf.status`, off `targum:docs`): every part read, or the whole marked done.
     A portion or a daily page is not on the shelf, so its own record says. */
  function finishedText(reader, place) {
    if (!shelf || !shelf.status) return false;
    var text = reader || (place && place.hash ? { document: place.hash, away: true } : null);
    return !!text && shelf.status(text).kind === "finished";
  }

  /* What Continue holds, newest first: the reader's places, then the texts this browser
     opened before there were places, then what they uploaded and have not opened, and
     builds still running. One card a text, and none for a text the reader has finished
     (design.md §12, "Continue is for unfinished reading", 2026-11-20): Continue is where
     to pick up, and a finished text has nowhere left to pick up. `withFinished` keeps
     them, for the one question of whether the reader has opened anything at all. */
  function gatherContinue(readers, places, building, opened, code, most, withFinished) {
    var byDocument = {};
    var byFolder = {};
    readers.forEach(function (reader) {
      if (reader.document) byDocument[reader.document] = reader;
      if (reader.name) byFolder[reader.name] = reader;
    });
    var seen = {};
    var cards = [];
    var tapped = stored("targum:tapped");
    // Under the language the menu is on, and under any other whose words the reader has
    // tapped in this text (targum-internal#777, step 5): the daf, Aramaic, comes home on
    // the Hebrew side once its Mishnah's words are looked up there.
    function inCode(language, hash) {
      if (!code || !language || shelf.base(language) === code) return true;
      var taps = hash && tapped[hash];
      return !!(taps && typeof taps === "object" && taps[code]);
    }
    places.forEach(function (place) {
      // A text's hash changes when it is rebuilt, so a place left before a rebuild holds
      // a hash no reader on the shelf has. Its address still names the text's folder,
      // which a rebuild keeps: one video was three cards on 2026-10-11, two of them
      // without a title, until the folder was asked too.
      var folder = folderOf(place.path);
      var reader = byDocument[place.hash] || (folder && byFolder[folder]) || null;
      if (seen[place.hash] || (folder && seen["/" + folder])) return;
      if (!reader && !place.path) return;
      // A place with no text on the shelf and no title of its own would be a card with
      // nothing to say what it is.
      if (!reader && !place.title) return;
      var language = reader ? reader.language : place.language;
      if (!inCode(language, place.hash) && !(reader && inCode(language, reader.document))) return;
      // Places come newest first, so the first one for a text is where Pick up goes.
      seen[place.hash] = true;
      if (folder) seen["/" + folder] = true;
      if (reader && reader.document) seen[reader.document] = true;
      if (!withFinished && finishedText(reader, place)) return;
      cards.push({ at: place.at, reader: reader, place: place });
    });
    readers.forEach(function (reader) {
      if (!reader.document || seen[reader.document] || !inCode(reader.language, reader.document)) return;
      var when = opened[reader.document] || 0;
      var upload = !reader.entry && !reader.shared;
      // An upload counts from when it arrived, opened or not: what you brought is what
      // you came back for.
      var at = Math.max(when, upload ? (reader.built || 0) * 1000 : 0);
      if (!at) return;
      seen[reader.document] = true;
      if (!withFinished && finishedText(reader, null)) return;
      cards.push({ at: at, reader: reader, place: null });
    });
    building.forEach(function (job) {
      if (!inCode(job.language)) return;
      cards.push({ at: Number(job.made || 0) * 1000 || Date.now(), job: job });
    });
    cards.sort(function (a, b) {
      // A build first: it is the newest thing there is, and the one being waited on.
      if (!!a.job !== !!b.job) return a.job ? -1 : 1;
      return b.at - a.at;
    });
    return cards.slice(0, most || CONTINUE_AT_MOST);
  }

  // The folder a reader's address names: `/reader/<name>/…`, for a place whose text is
  // not on the shelf this page was handed.
  function folderOf(path) {
    var found = /^\/reader\/([^/?#]+)/.exec(String(path || ""));
    if (!found) return "";
    try {
      return decodeURIComponent(found[1]);
    } catch (e) {
      return found[1];
    }
  }

  function coverFor(reader, title, language, path) {
    return covers.picture(reader || { name: folderOf(path), title: title, language: language }, {
      keyed: keyed,
    });
  }

  //: The language home is drawn in, which a card in another language says it is not.
  var shownCode = "";
  function mixWord(language) {
    var written = shelf.base(language || "");
    if (!shownCode || !written || written === shownCode) return "";
    var names = window.TARGUM_LANGUAGES || {};
    if (!names[written] || !names[shownCode]) return "";
    return t("library.mix.with", "{written} text, with {shelf}", { written: names[written], shelf: names[shownCode] });
  }

  function tag(text, kind) {
    return el("span", "tag home-tag" + (kind ? " is-" + kind : ""), text);
  }

  /* "New · <name>": the name is what the reader subscribed under, a Hebrew channel's
     own name as often as not, so it stands in an isolate of its own direction inside
     the tag's English (design.md §14, line 3; home QA, 2026-10-18). */
  function newTag(name, language) {
    var said = t("home.card.new-from", "New · {name}");
    var span = el("span", "tag home-tag is-new");
    var parts = said.split("{name}");
    span.appendChild(document.createTextNode(parts[0]));
    if (parts.length > 1) {
      var who = el("bdi", "", name || "");
      who.setAttribute("dir", "auto");
      // A name in Hebrew letters is in the language subscribed to; a series' name is
      // the catalogue's own, in the desk's language, and keeps the tag's.
      if (/[\u0590-\u05FF]/.test(name || "")) who.setAttribute("lang", language || "he");
      span.appendChild(who);
      span.appendChild(document.createTextNode(parts.slice(1).join("{name}")));
    }
    return span;
  }

  function bar(share, building) {
    var line = el("span", "meter home-bar" + (building ? " is-building" : ""));
    line.setAttribute("aria-hidden", "true");
    var fill = el("span", "home-fill");
    fill.style.setProperty("--done", String(Math.max(0, Math.min(1, share))));
    line.appendChild(fill);
    return line;
  }

  function titled(text, language) {
    var title = el("bdi", "home-card-title", text);
    title.setAttribute("lang", language || "und");
    return title;
  }

  function textCard(card, docs) {
    var reader = card.reader || {
      title: card.place.title,
      language: card.place.language,
      document: card.place.hash,
    };
    var place = card.place;
    var item = el("li", "card home-card");
    var link = el("a", "home-card-open");
    var ahead = nextUnfinished(card.reader, place, docs);
    var href =
      ahead && ahead.path
        ? ahead.path
        : place && place.path
          ? place.path
          : "/reader/" + encodeURIComponent(reader.name) + "/reader/index.html";
    link.href = keyed(href);
    item.appendChild(coverFor(card.reader, reader.title, reader.language, place && place.path));

    var total = partsOf(reader);
    var at = ahead && ahead.path ? ahead.n : partNumber(reader, place);
    var what = kindWord(reader);
    var chapters = chaptered(reader);
    if (total > 1 && at) {
      what = chapters
        ? t("home.back.chapter-of", "{kind} · chapter {n} of {total}", { kind: what, n: at, total: total })
        : t("home.card.part-of", "{kind} · part {n} of {total}", { kind: what, n: at, total: total });
    }
    // The tag is what it is and which part (board Main: "Video · part 4 of 4"), an
    // upload too; that it was yours is said in the line under the title (audit Q7).
    var upload = card.reader && !card.reader.entry && !card.reader.shared;
    // A text in another language, here because its words were tapped in this one, says
    // the mix where its kind would be: "Aramaic text, with Hebrew" (#777, step 5).
    var mix = mixWord(reader.language);
    if (mix) what = what === kindWord(reader) ? mix : what.replace(kindWord(reader), mix);
    item.appendChild(tag(what));

    var named = cardName(reader);
    link.appendChild(titled(named.text, named.lang));
    item.appendChild(link);

    var facts = [];
    if (upload) facts.push(t("home.card.uploaded", "Uploaded by you"));
    if (wholeSaid(reader)) facts.push(wholeSaid(reader));
    if (!place && card.reader && !(stored("targum:opened")[reader.document] || 0)) {
      facts.push(t("home.card.not-opened", "Not opened yet"));
    }
    if (facts.length) item.appendChild(el("span", "home-card-facts", facts.join(" · ")));
    // The bar is the figure beside it: how much of the text you know (board Main, "274
    // of 379 known" over a bar 72% full). It drew the parts finished, so an opened text
    // showed an empty track under "You know 20%"; where you are in it is the tag's
    // "part 3 of 150" (2026-10-09). No figure, no bar.
    if (wholeShare(reader)) item.appendChild(bar(wholeShare(reader)));

    var go;
    var medium = mediumOf(reader);
    if (place && place.seconds > 0 && medium !== "read" && !(ahead && ahead.path)) {
      go = t("home.card.pick-up-at-time", "Pick up at {time}", { time: clock(place.seconds) });
    } else if (place && total > 1 && at && chapters) {
      // A book's or a Tanakh book's part is a chapter (board Main: "Pick up at chapter 2").
      go = t("home.card.pick-up-at-chapter", "Pick up at chapter {n}", { n: at });
    } else if (place && total > 1 && at) {
      go = t("home.card.pick-up-at-part", "Pick up at part {n}", { n: at });
    } else if (place || (card.reader && stored("targum:opened")[reader.document])) {
      // Opened before there were places: the reader keeps its own place on the page.
      go = t("home.card.pick-up", "Pick up");
    } else {
      go = {
        read: t("home.card.read", "Read"),
        listen: t("home.card.listen", "Listen"),
        watch: t("home.card.watch", "Watch"),
      }[medium];
    }
    var press = el("span", "home-card-go", go);
    press.setAttribute("aria-hidden", "true");
    item.appendChild(press);
    // The link says the whole of it to a screen reader: what, and where it picks up.
    link.setAttribute("aria-label", named.text + " — " + go);
    return item;
  }

  /* What a build waiting on Home is called (targum-internal#691): its title, never an
     address where a title is known; where none is, the show it is from, or the site's
     name — still never the address. */
  function addressed(text) {
    return /^[a-z][a-z0-9+.-]*:\/\//i.test(String(text || "").trim());
  }
  function siteName(text) {
    var found = /^[a-z][a-z0-9+.-]*:\/\/([^/?#:]+)/i.exec(String(text || "").trim());
    return found ? found[1].replace(/^www\./, "") : "";
  }
  function buildName(job) {
    if (job.title && !addressed(job.title)) return job.title;
    return job.show || siteName(job.title || job.source) || "";
  }
  function buildTag(job) {
    return {
      suggested: t("home.card.getting-ready-suggested", "Suggested · getting ready"),
      subscribed: t("home.card.getting-ready-subscribed", "Subscribed · getting ready"),
      library: t("home.card.getting-ready-library", "Library · getting ready"),
    }[job.came] || t("home.card.getting-ready", "Uploaded · getting ready");
  }

  /* A build that has just left the line, cancelled or stopped from its card: kept on
     Continue with what was said about it until that has been read, and only then gone.
     The shelf asks `/jobs` every three seconds while anything builds, and the next draw
     dropped the card at once, so "Cancelled. Nothing was used." was never seen (#695). */
  var LEAVING_MS = 4000;
  var leaving = {};
  function stillLeaving(building) {
    var now = Date.now();
    var there = {};
    (building || []).forEach(function (job) {
      there[job.id] = true;
    });
    var out = (building || []).slice();
    Object.keys(leaving).forEach(function (id) {
      var one = leaving[id];
      if (one.until <= now) {
        delete leaving[id];
        return;
      }
      if (!there[id]) out.push(one.job);
    });
    return out;
  }

  // The tile's link glyph, for a build named by nothing but its address.
  function linkGlyph() {
    var ns = "http://www.w3.org/2000/svg";
    var svg = document.createElementNS(ns, "svg");
    svg.setAttribute("class", "home-link-glyph");
    svg.setAttribute("viewBox", "0 0 16 16");
    svg.setAttribute("aria-hidden", "true");
    svg.setAttribute("focusable", "false");
    var path = document.createElementNS(ns, "path");
    path.setAttribute("d", "M6.8 9.2a3 3 0 0 0 4.2 0l2-2a3 3 0 0 0-4.2-4.2l-.8.8M9.2 6.8a3 3 0 0 0-4.2 0l-2 2a3 3 0 0 0 4.2 4.2l.8-.8");
    svg.appendChild(path);
    return svg;
  }

  function buildCard(job) {
    var item = el("li", "card home-card is-building");
    item.setAttribute("role", "status");
    if (job.id) item.setAttribute("data-job", String(job.id));
    var name = buildName(job);
    // The tile is the show's letter where there is a show, else the title's; never an
    // address's "h". On its kind's colour, as the pick that started it was: an episode
    // was clay on the pick and grey once building (#695).
    var tileOf = job.show || (name && !addressed(name) && name !== siteName(job.title || job.source) ? name : "");
    var tile = covers.picture(
      { title: tileOf || "\u00b7", language: job.language, kind: job.kind || (job.show ? "podcast" : "") },
      { keyed: keyed }
    );
    // Named by nothing but its address: a link, drawn, never an empty grey block.
    if (!tileOf) {
      var glyph = tile.querySelector(".glyph");
      if (glyph) {
        glyph.textContent = "";
        glyph.appendChild(linkGlyph());
      }
    }
    item.appendChild(tile);
    item.appendChild(tag(buildTag(job), "building"));
    item.appendChild(titled(name, job.title && !addressed(job.title) ? job.language : "und"));
    // The show, who presents it where its feed said, and who makes it.
    var from = [job.show, job.presenter, job.by].filter(Boolean);
    if (from.length && from[0] !== name) {
      var line = el("span", "home-card-facts home-card-from");
      from.forEach(function (one, at) {
        if (at) line.appendChild(document.createTextNode(" \u00b7 "));
        line.appendChild(nameIn(el("bdi", "", one), one, job.language));
      });
      item.appendChild(line);
    }
    var gone = leaving[job.id];
    if (gone) {
      // Cancelled or stopped: what was said about it, and nothing to press.
      var said = el("span", "home-card-facts home-card-said", gone.words || "");
      item.appendChild(said);
      return item;
    }
    /* Where it has got to, as the bell and Upload's waiting card say it (design.md §12,
       "A pressed card follows its build"): one waiting in line says how many are ahead
       of it, with no bar, since nothing of it is done; one running says the server's
       line, and the bar how far it has got. A queued build drew the running one's
       sliver and the same words (#695). */
    var queued = job.stage === "queued";
    var where = "";
    if (queued && Number(job.behind) > 0) {
      where = tn("building.waiting-behind", Number(job.behind), "Waiting behind {n} build", "Waiting behind {n} builds");
    } else if (job.said) {
      where = String(job.said);
    } else if (job.total > 1) {
      where = t("shelf.building.share", "{n}% done", { n: Math.floor((job.done / job.total) * 100) });
    }
    if (where) item.appendChild(el("span", "home-card-facts home-card-where", where));
    if (!queued) item.appendChild(bar(job.total > 0 ? job.done / job.total : 0.1, true));
    var waiting = el("span", "home-card-go is-waiting", t("home.card.opens-when-ready", "Opens when it’s ready"));
    item.appendChild(waiting);
    // Cancel, where it is the reader's to cancel (targum-internal#694): a quiet press
    // under the card's line, never its primary. Once it has left the line the card stays
    // with what was said, until that has been read.
    var undo = window.TargumCancel
      ? window.TargumCancel.control(job, {
          gone: function (state, words) {
            waiting.hidden = true;
            leaving[job.id] = { job: job, words: words || "", until: Date.now() + LEAVING_MS };
            setTimeout(function () {
              delete leaving[job.id];
              // This card, and any later draw of it that the shelf's redraws made.
              if (item.parentNode) item.parentNode.removeChild(item);
              var list = document.getElementById("continue-cards");
              var drawn = list ? list.querySelectorAll('[data-job="' + String(job.id).replace(/"/g, "") + '"]') : [];
              Array.prototype.forEach.call(drawn, function (one) {
                if (one.parentNode) one.parentNode.removeChild(one);
              });
              if (window.TargumBuilding && window.TargumBuilding.ask) window.TargumBuilding.ask();
            }, LEAVING_MS);
          },
        })
      : null;
    if (undo) {
      undo.classList.add("home-card-cancel");
      item.appendChild(undo);
    }
    return item;
  }

  /* A followed series' newest instalment, the first time this browser sees it: the first
     card, marked New, and a line in the bell, as Learn's sheet did (2026-09-11). Seen
     once it is pressed. Hebrew's: under another language these are not this page's. */
  function seriesCard(one) {
    var follow = window.TargumFollow;
    var inst = one.instalment;
    var item = el("li", "card home-card is-new");
    var link = el("a", "home-card-open");
    link.href = keyed(follow.readerOf(one));
    var title = inst.hebrew || inst.title;
    item.appendChild(coverFor(null, title, "he", follow.readerOf(one)));
    item.appendChild(newTag(one.name, "he"));
    link.appendChild(titled(title, inst.hebrew ? "he" : "und"));
    item.appendChild(link);
    var when = /\d/.test(title || "") ? "" : follow.whenSaid(inst.when);
    if (when) item.appendChild(el("span", "home-card-facts", when));
    var go = t("home.card.read", "Read");
    item.appendChild(el("span", "home-card-go", go));
    link.setAttribute("aria-label", title + " — " + go);
    link.addEventListener("click", function () {
      follow.markSeen(one.id, inst.id);
    });
    return item;
  }

  /* What a subscription brought and the reader has not opened from here (design.md §12,
     "A subscription is the account's, and what it brings comes under Continue",
     2026-10-09): first, marked New and named by what it came from. A series' instalment
     or a video that got ready by itself opens as its text; a news article is a link to
     the Upload page with its address in the box. Opening one says so to the account, so
     it is New on no device after. */
  function topicName(key) {
    return {
      world: t("subs.topic.world", "World"),
      politics: t("subs.topic.politics", "Politics"),
      economy: t("subs.topic.economy", "Economy"),
      culture: t("subs.topic.culture", "Culture"),
      science: t("subs.topic.science", "Science"),
      tech: t("subs.topic.tech", "Technology"),
      sport: t("subs.topic.sport", "Sport"),
      health: t("subs.topic.health", "Health"),
    }[key] || key;
  }

  function newCard(item) {
    var name = item.kind === "topic" ? topicName(item.topic) : item.name;
    var card = el("li", "card home-card is-new");
    var link = el("a", "home-card-open");
    link.href = keyed(item.door);
    var reader = /^\/reader\//.test(item.door) ? null : undefined;
    card.appendChild(coverFor(reader, item.title, item.language, item.door));
    card.appendChild(newTag(name, item.language));
    link.appendChild(titled(item.title, item.language));
    card.appendChild(link);
    var facts = [];
    if (item.seconds > 0) facts.push(t("home.minutes", "{n} min", { n: Math.max(1, Math.round(item.seconds / 60)) }));
    if (facts.length) card.appendChild(el("span", "home-card-facts", facts.join(" · ")));
    var go = {
      channel: t("home.card.watch", "Watch"),
      podcast: t("home.card.listen", "Listen"),
    }[item.kind] || t("home.card.read", "Read");
    card.appendChild(el("span", "home-card-go", go));
    link.setAttribute("aria-label", item.title + " — " + go);
    link.addEventListener("click", function () {
      seen(item);
    });
    return card;
  }

  function seen(item) {
    try {
      fetch(keyed("/subscriptions/seen"), {
        method: "POST",
        credentials: "same-origin",
        keepalive: true,
        headers: keyHeaders({ "Content-Type": "application/json" }),
        body: JSON.stringify({ subscription: item.subscription, key: item.key }),
      }).catch(function () {});
    } catch (e) {}
  }

  //: How many New cards lead Continue at most.
  var NEW_AT_MOST = 2;

  function drawContinue(cards, fresh, brought) {
    var host = document.getElementById("continue");
    var list = document.getElementById("continue-cards");
    if (!host || !list) return;
    list.textContent = "";
    // What leads is said over it (board SubHome): new things first, when there are any.
    var note = document.getElementById("continue-note");
    if (note) {
      note.textContent =
        (brought && brought.length) || (fresh && fresh.length)
          ? t("home.continue.note-new", "New from your subscriptions first, then what you opened or uploaded")
          : t("home.continue.note", "What you opened or uploaded, newest first");
    }
    // And counted on the Subscriptions tab, so the tab says there is something in it.
    var count = document.getElementById("subs-new");
    if (count) {
      var n = (brought || []).length;
      count.textContent = n ? tn("home.subs.new", n, "{n} new", "{n} new") : "";
    }
    var docs = stored("targum:docs");
    (brought || []).slice(0, NEW_AT_MOST).forEach(function (item) {
      list.appendChild(newCard(item));
    });
    (fresh || []).slice(0, 1).forEach(function (one) {
      list.appendChild(seriesCard(one));
    });
    cards.slice(0, CONTINUE_AT_MOST - list.children.length).forEach(function (card) {
      list.appendChild(card.job ? buildCard(card.job) : textCard(card, docs));
    });
    host.hidden = !list.children.length;
  }

  /* --- welcome back ----------------------------------------------------------------------- */

  /* Boards WelcomeBackDesk and WelcomeBackPhone (design.md §12, "Home says welcome back
     after a week away", 2026-10-09). Home takes this form when the newest place the reader
     has in any text, in any language, is seven days old or more: the gap is read off places
     that already exist and is never shown. Reading anything moves a place and ends it.
     The text they stopped in, in the menu's language, is the large card; Continue goes on
     without it. Returns that card, or null for an ordinary day. */
  function welcomeBack(places, cards, now) {
    if (!places.length) return null;
    var newest = 0;
    places.forEach(function (place) {
      if (place.at > newest) newest = place.at;
    });
    if (!newest || (now || Date.now()) - newest < AWAY_MS) return null;
    for (var i = 0; i < cards.length; i++) {
      if (cards[i].place && !cards[i].job) return cards[i];
    }
    return null;
  }

  function dayOf(ms) {
    var code = words.language || "en";
    try {
      // "24 September", as the board and /about write a day (§12, 2026-09-28).
      return new Date(Number(ms)).toLocaleDateString(code === "en" ? "en-GB" : code, {
        day: "numeric",
        month: "long",
      });
    } catch (e) {
      return new Date(Number(ms)).toDateString();
    }
  }

  // A sentence with a title in it: the title in its own isolate and its own face, the
  // rest in the catalogue's words for the desk's language.
  function sentenceWith(host, said, title, language) {
    host.textContent = "";
    var parts = said.split("{title}");
    host.appendChild(document.createTextNode(parts[0]));
    if (parts.length > 1) {
      var name = el("bdi", "", title);
      name.setAttribute("lang", language || "und");
      host.appendChild(name);
      host.appendChild(document.createTextNode(parts.slice(1).join("{title}")));
    }
  }

  function playGlyph() {
    var ns = "http://www.w3.org/2000/svg";
    var svg = document.createElementNS(ns, "svg");
    svg.setAttribute("viewBox", "0 0 14 14");
    svg.setAttribute("aria-hidden", "true");
    var path = document.createElementNS(ns, "path");
    path.setAttribute("d", "M3 1.5v11l9.5-5.5z");
    svg.appendChild(path);
    return svg;
  }

  function drawWelcome(card, due) {
    var host = document.getElementById("welcome-back");
    if (!host) return;
    if (!card) {
      host.hidden = true;
      return;
    }
    var place = card.place;
    var reader = card.reader || { title: place.title, language: place.language, document: place.hash };
    var total = partsOf(reader);
    var at = partNumber(reader, place);
    // A book's part is a chapter; a recording's or a video's is a part, as the board says.
    var medium = mediumOf(reader);
    var chapters = chaptered(reader);
    var when = dayOf(place.at);
    var line;
    if (total > 1 && at && chapters) {
      line = t("home.back.line-chapter", "Welcome back. You stopped at chapter {n} of {title} on {date}.", { n: at, date: when });
    } else if (total > 1 && at) {
      line = t("home.back.line-part", "Welcome back. You stopped at part {n} of {title} on {date}.", { n: at, date: when });
    } else {
      line = t("home.back.line", "Welcome back. You stopped in {title} on {date}.", { date: when });
    }
    sentenceWith(document.getElementById("welcome-back-line"), line, withoutSite(reader.title), reader.language);

    var pick = document.getElementById("welcome-pick");
    pick.textContent = "";
    var href = place.path || "/reader/" + encodeURIComponent(reader.name) + "/reader/index.html";
    var media = el("div", "welcome-media");
    media.appendChild(coverFor(card.reader, reader.title, reader.language, place.path));
    var length = Number(reader.seconds || 0);
    var through = medium !== "read" && place.seconds > 0 && length > 0 ? place.seconds / length : total > 1 && at ? (at - 1) / total : 0;
    if (through > 0) {
      var where = el("span", "welcome-where");
      where.setAttribute("aria-hidden", "true");
      var done = el("span");
      done.style.setProperty("--done", String(Math.min(1, through)));
      where.appendChild(done);
      media.appendChild(where);
    }
    pick.appendChild(media);

    var what = el("div", "welcome-what");
    var kind = kindWord(reader);
    if (total > 1 && at) {
      kind = chapters
        ? t("home.back.chapter-of", "{kind} · chapter {n} of {total}", { kind: kind, n: at, total: total })
        : t("home.card.part-of", "{kind} · part {n} of {total}", { kind: kind, n: at, total: total });
    }
    what.appendChild(tag(kind));
    var title = el("h2", "welcome-title");
    var called = cardName(reader);
    title.setAttribute("lang", called.lang || "und");
    title.setAttribute("dir", "auto");
    title.textContent = called.text;
    what.appendChild(title);
    var facts = el("span", "welcome-facts");
    if (place.seconds > 0 && medium !== "read") {
      facts.appendChild(document.createTextNode(t("home.back.stopped-at", "Stopped at {time}", { time: clock(place.seconds) })));
    }
    if (wholeSaid(reader)) {
      if (facts.childNodes.length) facts.appendChild(document.createTextNode(" · "));
      facts.appendChild(el("strong", "", wholeSaid(reader)));
    }
    if (facts.childNodes.length) what.appendChild(facts);
    if (wholeShare(reader)) what.appendChild(bar(wholeShare(reader)));
    var go = el("a", "welcome-go");
    go.href = keyed(href);
    if (medium !== "read") go.appendChild(playGlyph());
    go.appendChild(document.createTextNode(t("home.back.pick-up", "Pick up where you stopped")));
    what.appendChild(go);
    pick.appendChild(what);

    var dueLine = document.getElementById("welcome-due");
    var dueSays = document.getElementById("welcome-due-says");
    if (dueLine && dueSays) {
      dueLine.hidden = !(due > 0);
      if (due > 0) {
        var said = tn("home.back.due", due, "{n} of your words is due a look", "{n} of your words are due a look", { n: "{count}" });
        var bits = said.split("{count}");
        dueSays.textContent = "";
        dueSays.appendChild(document.createTextNode(bits[0]));
        dueSays.appendChild(el("strong", "", String(due)));
        dueSays.appendChild(document.createTextNode(bits.slice(1).join("")));
      }
    }
    host.hidden = false;
  }

  /* The words still being learned that have not been marked since the reader left
     (`/account/due`): not a schedule, a count of rows that already exist. Nought, or
     signed out, and the line is left out. */
  var dueAsked = {};
  var dueKnown = {};
  function dueSince(code, since) {
    var asked = code + ":" + since;
    if (!dueAsked[asked]) {
      dueAsked[asked] = ask("/account/due?language=" + encodeURIComponent(code) + "&since=" + encodeURIComponent(since))
        .then(function (answer) {
          return (answer && Number(answer.due)) || 0;
        })
        .catch(function () {
          return 0;
        });
    }
    return dueAsked[asked];
  }

  /* --- one to try next ------------------------------------------------------------------ */

  /* What became of a suggestion (targum-internal#612; privacy notice clause 3.6 as amended
     2026-11-01): shown, opened, finished, or set aside by Something else, with where it
     came from, a find's pool id and the share of its running words the chooser estimated
     the reader to know. Handed to `events.js`, which keeps nothing unless the box keeps
     the record and the reader has it on. */
  var SUGGEST_OPENED = "targum:suggest-opened";
  var shownOnce = {};
  var aboutSaid = false;
  function suggestNote(act, row) {
    var events = window.TargumEvents;
    if (!events || !events.note || !row || !row.id) return;
    if (!aboutSaid && events.about) {
      // Home is no text: each suggestion names its own (`events.js`).
      events.about({ document: "", language: "", address: keyed });
      aboutSaid = true;
    }
    var event = {
      kind: "suggest",
      act: act,
      document: String(row.id),
      origin: row.origin === "find" || row.find ? "find" : "shelf",
      language: String(row.language || ""),
    };
    if (event.origin === "find" && typeof row.find === "number") event.pool = row.find;
    // The share the chooser went by: the estimate where there was one (design.md §12,
    // "The chooser estimates the words you have not marked", 2026-11-01), else the marks.
    if (typeof row.expected_share === "number") event.coverage = row.expected_share;
    else if (typeof row.running_share === "number") event.coverage = row.running_share;
    // A pick the reader asked for with "Show me something harder" says so (2026-11-02).
    if (row.harder === true) event.harder = true;
    events.note(event);
  }
  function suggestShown(row) {
    var at = String(row.id);
    if (shownOnce[at]) return;
    shownOnce[at] = true;
    suggestNote("shown", row);
  }
  /* Opened from the card: noted now, and remembered in this browser until it is finished
     here, so the finish can be said too. Stored only as long as that takes. */
  function suggestOpened(row, folder) {
    // Said once: a find's build finishing comes back here only to remember its folder.
    if (!folder) suggestNote("opened", row);
    var opened = stored(SUGGEST_OPENED);
    var was = opened[String(row.id)] || {};
    opened[String(row.id)] = {
      id: String(row.id),
      origin: row.origin === "find" || row.find ? "find" : "shelf",
      find: typeof row.find === "number" ? row.find : was.find,
      running_share: typeof row.running_share === "number" ? row.running_share : was.running_share,
      expected_share: typeof row.expected_share === "number" ? row.expected_share : was.expected_share,
      language: String(row.language || ""),
      harder: row.harder === true || was.harder === true,
      folder: folder || was.folder || "",
      at: Date.now(),
    };
    keepSuggested(opened);
  }
  function keepSuggested(opened) {
    try {
      if (window.targumKeep) window.targumKeep(SUGGEST_OPENED, JSON.stringify(opened));
      else localStorage.setItem(SUGGEST_OPENED, JSON.stringify(opened));
    } catch (e) {}
  }
  //: A suggestion opened and never finished is forgotten after this long.
  var SUGGEST_KEPT_MS = 60 * 24 * 60 * 60 * 1000;
  /* The suggestions opened from the card that are now finished: a catalogue text by its
     id, a find by the folder its build made. Each is said once and then forgotten. */
  function suggestFinished(readers) {
    var opened = stored(SUGGEST_OPENED);
    var ids = Object.keys(opened);
    if (!ids.length) return;
    var docs = stored("targum:docs");
    var done = { entries: {}, folders: {} };
    (readers || []).forEach(function (reader) {
      if (progress(reader, docs) < 1) return;
      if (reader.entry) done.entries[String(reader.entry)] = true;
      if (reader.name) done.folders[String(reader.name)] = true;
    });
    var changed = false;
    ids.forEach(function (id) {
      var was = opened[id] || {};
      if (done.entries[id] || (was.folder && done.folders[was.folder])) {
        suggestNote("finished", was);
        delete opened[id];
        changed = true;
      } else if (Date.now() - Number(was.at || 0) > SUGGEST_KEPT_MS) {
        delete opened[id];
        changed = true;
      }
    });
    if (changed) keepSuggested(opened);
  }

  // What this reader has finished, by catalogue id, so it is not suggested again.
  function finished(readers) {
    var docs = stored("targum:docs");
    var ids = [];
    readers.forEach(function (reader) {
      if (reader.entry && progress(reader, docs) >= 1 && ids.indexOf(reader.entry) < 0) ids.push(reader.entry);
    });
    return ids;
  }

  function drawTry(row, first) {
    if (ONE_CARD) return drawPick(row, first);
    var host = document.getElementById("try-next");
    if (!host) return;
    host.textContent = "";
    var already =
      !!row &&
      (continuing.entries.indexOf(String(row.id)) >= 0 ||
        continuing.folders.some(function (folder) {
          var to = String(row.reader || "");
          return (
            to.indexOf("/reader/" + encodeURIComponent(folder) + "/") >= 0 ||
            to.indexOf("/reader/" + folder + "/") >= 0
          );
        }));
    if (!row || !row.id || already) {
      host.hidden = true;
      return;
    }
    var reader = {
      id: row.id,
      entry: row.id,
      title: row.title,
      language: row.language || "he",
      kind: row.kind,
      register: row.register,
      drawn: row.drawn,
    };
    // A web find (targum-internal#619) has no picture of ours and none is fetched from
    // its site: the letter tile.
    if (row.find) reader.picture = false;
    host.appendChild(coverFor(reader, row.title, row.language));
    var what = el("div", "try-what");
    // A Hebrew beginner's one card is their next scene (design.md §12, 2026-10-27): the
    // picture, the scene and one line, "Start here" until a scene is under way.
    var scene = row.scene || null;
    var label = scene
      ? scene.first
        ? t("home.try.scene.first", "Start here")
        : t("home.try.scene.next", "Your next scene")
      : row.find
        ? t("home.try.find", "From the news")
        : first
          ? t("home.try.first", "One to start with")
          : t("home.try.next", "One to try next");
    what.appendChild(el("p", "home-label", label));
    if (scene) host.setAttribute("data-scene", scene.first ? "first" : "next");
    else host.removeAttribute("data-scene");
    what.appendChild(titled(row.title, row.language || "he"));
    var facts = [];
    if (scene) row = Object.assign({}, row, { because: "", minutes: 0 });
    if (row.because) facts.push(row.because);
    if (row.minutes) facts.push(t("home.minutes", "{n} min", { n: row.minutes }));
    if (row.find && row.host) facts.push(row.host);
    if (facts.length) what.appendChild(el("p", "home-card-facts", facts.join(" · ")));
    var open;
    if (row.find) {
      // What opening it uses, said before the press (design.md §12, "A web find is a
      // pasted link targum found", 2026-10-31): an article uses none.
      what.appendChild(
        el(
          "p",
          "home-card-facts try-credits",
          row.credits
            ? tn("home.find.uses-credits", row.credits, "Uses {n} credit", "Uses {n} credits")
            : t("home.find.uses-no-credits", "Uses none of your credits")
        )
      );
      open = el("button", "try-open", t("home.try.open", "Open it"));
      open.type = "button";
      open.addEventListener("click", function () {
        openFind(row, open, what);
      });
    } else {
      open = el("a", "try-open", t("home.try.open", "Open it"));
      // targum-internal#313: the press opens the text, not the library row.
      open.href = keyed(row.reader || "/open/" + encodeURIComponent(row.id));
      open.addEventListener("click", function () {
        suggestOpened(row);
      });
    }
    var presses = el("div", "try-presses");
    presses.appendChild(open);
    // Something else (targum-internal#612): the next best, of another kind where one is
    // as good, and nothing asked of the reader (David, 2026-10-31). Gone once there is
    // nothing else to offer.
    if (cardAsk.code && !cardAsk.spent) {
      var other = el("button", "try-else", t("home.try.else", "Something else"));
      other.type = "button";
      other.addEventListener("click", function () {
        somethingElse(row, first);
      });
      presses.appendChild(other);
    }
    what.appendChild(presses);
    host.appendChild(what);
    host.hidden = false;
    suggestShown(row);
  }

  /* Open on a web find (targum-internal#619): a pasted link's press on a link targum
     found. The server prices it as Add would; where the price is what the card said, the
     press is this tap and the build starts, and the page opens the text when it is
     ready. Where it costs more, or the site would not give it to us, nothing is built
     and Add takes over with the link, where the reader confirms or reads why. */
  var FIND_POLL_MS = 2500;
  var FIND_POLL_MOST = 240;
  function openFind(row, button, what) {
    button.disabled = true;
    var said = el("p", "home-card-facts try-status", t("home.find.getting", "Getting it ready…"));
    said.setAttribute("role", "status");
    what.appendChild(said);
    askWith("/finds/" + encodeURIComponent(row.find) + "/open", {})
      .then(function (got) {
        if (got && got.pressed && got.id) {
          suggestOpened(row);
          said.textContent = t("home.find.started", "We're getting it ready. You'll find it in Your targums.");
          if (window.TargumBuilding && window.TargumBuilding.ask) window.TargumBuilding.ask();
          return waitForFind(got.id, said, row);
        }
        if (got && got.confirm) {
          // Add takes over with the link: opened from the card, even if not yet built.
          suggestOpened(row);
          window.location.href = keyed(got.confirm);
          return;
        }
        throw new Error("not opened");
      })
      .catch(function () {
        button.disabled = false;
        said.textContent = t("home.find.failed", "We couldn't open that one. Try again, or choose Something else.");
      });
  }
  function waitForFind(id, said, findRow) {
    var asked = 0;
    function again() {
      asked += 1;
      return ask("/job/" + encodeURIComponent(id)).then(function (job) {
        if (job && job.stage === "done" && job.reader) {
          // The folder its build made, so its finish can be told on a later visit.
          if (findRow) suggestOpened(findRow, String(job.reader).split("/")[0]);
          window.location.href = keyed(
            "/reader/" + String(job.reader).split("/").map(encodeURIComponent).join("/")
          );
          return;
        }
        if (job && (job.error || job.blocked || job.stage === "failed" || job.stage === "blocked")) {
          said.textContent = job.said || job.blocked || job.error || t("home.find.failed", "We couldn't open that one. Try again, or choose Something else.");
          return;
        }
        if (asked >= FIND_POLL_MOST) return;
        return new Promise(function (resolve) {
          window.setTimeout(resolve, FIND_POLL_MS);
        }).then(again);
      });
    }
    return again();
  }

  /* What the card was last asked with, so Something else asks the same question with
     the text on the card set aside: the language, what is finished or in Continue, and
     every text set aside on this visit. Kept in the page for the visit and stored nowhere. */
  var cardAsk = { code: "", skip: [], aside: [], spent: false };
  function somethingElse(row, first) {
    var code = cardAsk.code;
    if (cardAsk.aside.indexOf(String(row.id)) < 0) cardAsk.aside.push(String(row.id));
    suggestNote("aside", row);
    askWith("/suggest", { language: code, skip: cardAsk.skip.concat(cardAsk.aside), instead_of: row.id })
      .then(function (got) {
        if (code !== suggesting) return;
        var next = got && got.suggestion;
        if (!next || !next.id) {
          cardAsk.spent = true;
          drawTry(row, first);
        } else {
          drawTry(next, first);
        }
        // The press was drawn again; the reader's place stays on it.
        var host = document.getElementById("try-next");
        var back = host && (host.querySelector(".try-else") || host.querySelector(".try-open"));
        if (back) back.focus();
      })
      .catch(function () {
        /* the card that was there stays */
      });
  }

  /* --- home's one card (design.md §12, "Home's one card finds what fits you",
     2026-11-01; targum-internal#615) -------------------------------------------------------
     Behind `TARGUM_FIND_BUTTON` (`data-find` on the body). One card: the pick, from the
     shelf or found on the web, with Read (or Watch), Something else and Topic. Something
     else asks the shelf for the next best; once the shelf has nothing more, it goes on to
     `/find`, which answers from the pool of finds at once or looks on the web, a look the
     page follows step by step and the reader can stop. A topic picks again at once. What
     a pick costs is said only where it costs something, and Read on a find builds it as
     the reader's own and opens it when it is ready (`openFind`'s press). Under the card,
     More that fit you: library texts at the reader's level, from the same chooser. */
  var ONE_CARD = !!document.body && document.body.getAttribute("data-find") === "1";
  var FIND_STEP_MS = 1500;
  var FIND_STEPS_MOST = 120;
  var oneCard = { row: null, first: false, chip: "", chipLabel: "", shown: [], look: "", left: null, chips: null, open: false, lastAsk: null, harder: [], retry: null, taught: {}, wordsOpen: false };

  function chevron() {
    var ns = "http://www.w3.org/2000/svg";
    var svg = document.createElementNS(ns, "svg");
    svg.setAttribute("class", "chev");
    svg.setAttribute("viewBox", "0 0 16 16");
    svg.setAttribute("aria-hidden", "true");
    svg.setAttribute("focusable", "false");
    svg.setAttribute("fill", "none");
    svg.setAttribute("stroke", "currentColor");
    svg.setAttribute("stroke-width", "1.6");
    var path = document.createElementNS(ns, "path");
    path.setAttribute("d", "M4 6l4 4 4-4");
    svg.appendChild(path);
    return svg;
  }

  function tick() {
    var ns = "http://www.w3.org/2000/svg";
    var svg = document.createElementNS(ns, "svg");
    svg.setAttribute("viewBox", "0 0 16 16");
    svg.setAttribute("aria-hidden", "true");
    svg.setAttribute("focusable", "false");
    var path = document.createElementNS(ns, "path");
    path.setAttribute("d", "M3.5 8.5l3 3 6-7");
    svg.appendChild(path);
    return svg;
  }

  function cardBody() {
    var host = document.getElementById("try-next");
    if (host) {
      host.textContent = "";
      host.hidden = false;
    }
    return host;
  }

  function cardLabel(row, first) {
    var label = document.getElementById("rc-label");
    if (!label) return;
    var scene = row && row.scene;
    label.textContent = scene
      ? scene.first
        ? t("home.try.scene.first", "Start here")
        : t("home.try.scene.next", "Your next scene")
      : first
        ? t("home.try.first", "One to start with")
        : t("home.try.next", "One to try next");
  }

  // The share known, said short (the copy review, 2026-11-01): only where we know some of
  // the reader's words, and never on the first pick of a reader with none.
  function percentOf(row) {
    var reason = (row && row.reason) || {};
    if ((reason.key === "suggest.known" || reason.key === "suggest.estimated") && reason.share) return reason.share;
    if (row && typeof row.percent === "number" && row.percent > 0) return row.percent;
    return 0;
  }

  // Whether a row's figure is our estimate rather than what the reader marked (design.md
  // §12, "A text's figure is our estimate until your marks settle it", 2026-11-04).
  function estimatedOf(row) {
    var reason = (row && row.reason) || {};
    return reason.key === "suggest.estimated" || (!!row && row.estimated === true);
  }

  // A pick's figure, short: "93% known", or ours, "About 93% (our estimate)", the label
  // quiet beside the number. One figure per text on every page.
  function shareLine(className, share, estimated) {
    if (!estimated) return el(className.tag || "p", className.name, t("home.card.known-short", "{n}% known", { n: share }));
    var line = el(className.tag || "p", className.name + " is-estimate", t("known.estimate.about", "About {n}%", { n: share }) + " ");
    line.appendChild(el("span", "estimate-ours", t("known.estimate.ours", "(our estimate)")));
    return line;
  }

  // A text's whole figure, as the Continue cards say it: the one figure every row and
  // playlist says for it too (`TargumStrings.figure`, targum-internal#716 P1-1). Nothing
  // where none of it is known yet: "0%" says nothing a card should.
  function wholeFigure(reader) {
    if (!reader || !reader.words) return null;
    var found = words.figure ? words.figure(reader) : null;
    return found && found.share > 0 ? found : null;
  }

  function wholeShare(reader) {
    var found = wholeFigure(reader);
    return found ? found.share : 0;
  }

  function wholeSaid(reader) {
    var found = wholeFigure(reader);
    if (!found) return "";
    var percent = found.percent;
    // Of the whole video, or the whole recording: a video is never called a text (§6;
    // #695).
    var medium = mediumOf(reader);
    if (found.estimated) {
      if (medium === "watch") return t("home.card.known-estimate.video", "You know about {share}% of the whole video (our estimate)", { share: percent });
      if (medium === "listen") return t("home.card.known-estimate.audio", "You know about {share}% of the whole recording (our estimate)", { share: percent });
      return t("home.card.known-estimate", "You know about {share}% of the whole text (our estimate)", { share: percent });
    }
    if (medium === "watch") return t("home.card.known.video", "You know {share}% of the whole video", { share: percent });
    if (medium === "listen") return t("home.card.known.audio", "You know {share}% of the whole recording", { share: percent });
    return t("home.card.known", "You know {share}% of the whole text", { share: percent });
  }

  function siteOf(host) {
    return String(host || "").replace(/^www\./, "");
  }

  function isVideo(row) {
    return !!row && (row.video || row.kind === "video" || row.kind === "talk");
  }

  // How a pick is opened: watched, listened to or read. The pick's press and the empty
  // card's "Read one at 78% known" both say it from here.
  function verbOf(row) {
    if (isVideo(row)) return "watch";
    if (row && row.find && row.kind === "podcast") return "listen";
    return "read";
  }

  /* Where it comes from (David, 2026-11-02; design.md §12): the outlet the row names, a
     find's publisher or a shelf text's credit, never a model's, and the day for a dated
     find. The name is the link and opens the original in a new tab; Read stays the press.
     A row with nowhere to send the reader names the outlet without a link. */
  function sourceDay(ms) {
    var code = words.language || "en";
    try {
      return new Date(Number(ms)).toLocaleDateString(code === "en" ? "en-GB" : code, {
        day: "numeric",
        month: "short",
      });
    } catch (e) {
      return "";
    }
  }

  function sourceLine(row, className) {
    var line = row && row.source_line;
    if (!line || !line.name) return null;
    var host = el("p", className);
    var name;
    if (line.url && /^https?:\/\//.test(line.url)) {
      name = el("a", "source-link");
      name.href = line.url;
      name.target = "_blank";
      name.rel = "noopener noreferrer";
      name.appendChild(nameIn(el("bdi", "", line.name), line.name, row.language));
      var arrow = el("span", "source-out", "\u2197");
      arrow.setAttribute("aria-hidden", "true");
      name.appendChild(arrow);
      name.setAttribute(
        "aria-label",
        t("home.source.open", "{outlet}, opens the original in a new tab", { outlet: line.name })
      );
    } else {
      name = nameIn(el("bdi", "", line.name), line.name, row.language);
    }
    host.appendChild(name);
    // Who presents it, as its feed said, then who makes the show where that is another
    // name (targum-internal#691): ערן סיקורל · כאן beside השעה הבינלאומית, each in its
    // own isolate, so a Latin name beside a Hebrew one keeps its order.
    [[line.presenter, "source-presenter"], [line.by, "source-by"]].forEach(function (said) {
      if (!said[0]) return;
      host.appendChild(document.createTextNode(" \u00b7 "));
      host.appendChild(nameIn(el("bdi", said[1], said[0]), said[0], row.language));
    });
    var day = line.date ? sourceDay(line.date) : "";
    if (day) host.appendChild(document.createTextNode(" \u00b7 " + day));
    return host;
  }

  // A podcast episode or a video names its show at a glance, under its title, and its
  // tile is the show's letter rather than the episode's (targum-internal#691): an
  // episode's title often opens with its date.
  function heardFind(row) {
    return !!(row && row.find && (row.kind === "podcast" || isVideo(row)) && row.source_line && row.source_line.name);
  }

  // The facts line: the kind for a library text, the site for a web find. Nothing else
  // tells the two apart (David, 2026-11-01). Where the source line names the outlet, the
  // site is said there instead, once.
  function factsOf(row) {
    var facts = [];
    var minutes = row.minutes ? t("home.minutes", "{n} min", { n: row.minutes }) : "";
    if (row.find) {
      if (isVideo(row)) facts.push(t("home.kind.video", "Video"));
      else if (row.kind === "podcast") facts.push(t("home.kind.podcast", "Podcast"));
      if (minutes) facts.push(minutes);
      if (row.host && !(row.source_line && row.source_line.name)) facts.push(siteOf(row.host));
    } else {
      facts.push(kindWord({ kind: row.kind, video: row.video }));
      if (minutes) facts.push(minutes);
    }
    return facts.join(" · ");
  }

  function pickBlock(row) {
    var pick = el("div", "rc-pick");
    var tileOf = heardFind(row) ? row.source_line.name : row.title;
    var reader = { id: row.id, entry: row.id, title: tileOf, language: row.language || "he", kind: row.kind, register: row.register, drawn: row.drawn };
    if (row.find) reader.picture = false;
    pick.appendChild(coverFor(reader, tileOf, row.language));
    var what = el("div", "rc-what");
    var title = titled(row.title, row.language || "he");
    title.setAttribute("dir", "auto");
    what.appendChild(title);
    pick.appendChild(what);
    return { pick: pick, what: what };
  }

  /* Filter (design.md §12, "Home's one card offers the words to learn first, and a pick
     moves easier or harder", 2026-11-05; targum-internal#615): one press in Topic's
     place, and one field holding Texts · Videos · Audio, How long, and the forty topics,
     each the same `.tab` pills, the chosen one filled. Nothing pressed means any, and a
     chosen pill pressed again lets it go. A press picks again at once, as a topic did,
     and the press then names what is chosen ("Videos · 5–15 min · Science"), in tonal.
     Audio is drawn only once the pool holds something to listen to. The media are said
     as the kinds they show, Texts · Videos · Audio, never as the verbs the pick's own
     press says: with Listen chosen the card had two Listens (David, 2026-11-13; §12,
     "A filter names what it shows, and Upload is not the card's press"). */
  var MEDIA = [
    ["read", "home.card.filter.read", "Texts"],
    ["watch", "home.card.filter.watch", "Videos"],
    ["listen", "home.card.filter.listen", "Audio"],
  ];
  var LENGTHS = [
    ["short", "home.card.filter.short", "Under 5 min"],
    ["mid", "home.card.filter.mid", "5\u201315 min"],
    ["long", "home.card.filter.long", "Over 15 min"],
  ];

  function said(list, value) {
    for (var n = 0; n < list.length; n++) if (list[n][0] === value) return t(list[n][1], list[n][2]);
    return "";
  }

  // What the card asks with: the topic, the medium and the length chosen, where any is.
  function filters() {
    var out = {};
    if (oneCard.chip) out.topics = [oneCard.chip];
    if (oneCard.medium) out.medium = oneCard.medium;
    if (oneCard.length) out.length = oneCard.length;
    return out;
  }

  function filtered() {
    return !!(oneCard.chip || oneCard.medium || oneCard.length);
  }

  function filterLabel() {
    var parts = [said(MEDIA, oneCard.medium), said(LENGTHS, oneCard.length), oneCard.chipLabel].filter(Boolean);
    return parts.length ? parts.join(" \u00b7 ") : t("home.card.filter", "Filter");
  }

  function topicPress(tonal) {
    var press = el("button", "btn " + (tonal || filtered() ? "tonal" : "text") + " rc-topic");
    press.type = "button";
    press.appendChild(document.createTextNode(filterLabel()));
    press.appendChild(chevron());
    press.setAttribute("aria-expanded", oneCard.open ? "true" : "false");
    press.setAttribute("aria-controls", "rc-topics");
    press.addEventListener("click", function () {
      oneCard.open = !oneCard.open;
      press.setAttribute("aria-expanded", oneCard.open ? "true" : "false");
      var field = document.getElementById("rc-topics");
      if (field) field.hidden = !oneCard.open;
      if (oneCard.open) fillTopics();
    });
    return press;
  }

  function pill(label, on, press) {
    var item = el("li");
    var button = el("button", "tab", label);
    button.type = "button";
    button.setAttribute("aria-pressed", on ? "true" : "false");
    button.addEventListener("click", press);
    item.appendChild(button);
    return item;
  }

  // A pill pressed: the ask says so, so the server can tally the press with no reader
  // (design.md §12, "The night's search leans toward the topics readers ask for").
  function pressedFilters() {
    var out = filters();
    out.pressed = true;
    return out;
  }

  function chooseFilter(what, value) {
    oneCard[what] = oneCard[what] === value ? "" : value;
    oneCard.open = false;
    askFind(pressedFilters());
  }

  function topicsField(body) {
    var field = el("div", "rc-topics rc-filter");
    field.id = "rc-topics";
    field.hidden = !oneCard.open;
    var media = el("ul", "tabs on-field rc-media");
    media.setAttribute("aria-label", t("home.card.filter.media", "Texts, videos or audio"));
    var group = el("div");
    group.appendChild(media);
    field.appendChild(group);
    var lengths = el("ul", "tabs on-field rc-lengths");
    group = el("div");
    var head = el("p", "home-label", t("home.card.filter.how-long", "How long"));
    head.id = "rc-how-long";
    lengths.setAttribute("aria-labelledby", "rc-how-long");
    group.appendChild(head);
    group.appendChild(lengths);
    field.appendChild(group);
    LENGTHS.forEach(function (one) {
      lengths.appendChild(
        pill(t(one[1], one[2]), oneCard.length === one[0], function () {
          chooseFilter("length", one[0]);
        })
      );
    });
    var list = el("ul", "tabs on-field rc-topic-tabs");
    group = el("div");
    head = el("p", "home-label", t("home.card.topic", "Topic"));
    head.id = "rc-topic-head";
    list.setAttribute("aria-labelledby", "rc-topic-head");
    group.appendChild(head);
    group.appendChild(list);
    field.appendChild(group);
    body.appendChild(field);
    if (oneCard.open) fillTopics();
  }

  // The forty topics, asked once a visit: the server orders them, the reader's likely ones
  // first, and says each in the page's language. The same answer says whether there is
  // anything to listen to.
  function fillTopics() {
    var field = document.getElementById("rc-topics");
    var list = field && field.querySelector(".rc-topic-tabs");
    var media = field && field.querySelector(".rc-media");
    if (!list || !media) return;
    var draw = function (answer) {
      media.textContent = "";
      MEDIA.forEach(function (one) {
        if (one[0] === "listen" && !answer.listen && oneCard.medium !== "listen") return;
        media.appendChild(
          pill(t(one[1], one[2]), oneCard.medium === one[0], function () {
            chooseFilter("medium", one[0]);
          })
        );
      });
      list.textContent = "";
      (answer.chips || []).forEach(function (chip) {
        var item = pill(chip.label, chip.topic === oneCard.chip, function () {
          var again = oneCard.chip === chip.topic;
          oneCard.chip = again ? "" : chip.topic;
          oneCard.chipLabel = again ? "" : chip.label;
          oneCard.open = false;
          askFind(pressedFilters());
        });
        if (chip.suggested) item.firstChild.classList.add("is-likely");
        list.appendChild(item);
      });
    };
    if (oneCard.chips) return draw(oneCard.chips);
    askWith("/find", { chips: true, language: cardAsk.code })
      .then(function (got) {
        oneCard.chips = { chips: (got && got.chips) || [], listen: !!(got && got.listen) };
        draw(oneCard.chips);
      })
      .catch(function () {});
  }

  function leftLine(body) {
    if (oneCard.left === null || oneCard.left === undefined || oneCard.left > 2) return;
    body.appendChild(el("p", "rc-quiet", tn("home.card.left", oneCard.left, "{n} web search left today", "{n} web searches left today")));
  }

  /* Words to know first (design.md §12, "Home's one card offers the words to learn
     first, and a pick moves easier or harder", 2026-11-05; targum-internal#614). A pick
     under 93% carries, folded behind one press, up to five of its own unknown words that
     come up three times or more, most often first (`preteach.py`). Fewer than three and
     there is no press. A tap opens the word's card as Your Words opens it; marking is the
     reader's act, nothing is marked by showing them, and a word marked known or ignored
     leaves the list. Asked of the server once a pick, and never for a scene. */
  var PRETEACH_UNDER = 93;
  var PRETEACH_LEAST = 3;
  var KNOWN_STEP = 9;
  var IGNORED_STEP = 0;

  function pickKey(row) {
    return row.find ? "find:" + row.find : "id:" + row.id;
  }

  // The words the reader has not settled since the server answered: their ledger in this
  // browser wins, as it does in the reader's own list (`preread.js`).
  function unsettled(list) {
    var ledger = stored("targum:vocab:" + (cardAsk.code || "he"));
    return (list || []).filter(function (word) {
      var held = ledger[word.lemma];
      return !(held && (held.status === KNOWN_STEP || held.status === IGNORED_STEP));
    });
  }

  function preteach(row, share) {
    if (!row || row.scene || !share || share >= PRETEACH_UNDER) return;
    var at = pickKey(row);
    var draw = function (list) {
      if (oneCard.row !== row) return;
      drawTaught(row, unsettled(list), true);
    };
    if (oneCard.taught[at]) return draw(oneCard.taught[at]);
    var asked = row.find ? { find: row.find } : { id: row.id };
    askWith("/find", { words: asked, language: cardAsk.code })
      .then(function (got) {
        oneCard.taught[at] = ((got && got.words) || []).map(function (word) {
          word.into = (got && got.into) || "";
          return word;
        });
        draw(oneCard.taught[at]);
      })
      .catch(function () {});
  }

  function timesSaid(n) {
    return tn("home.card.words.times", n, "{n} time in this text", "{n} times in this text");
  }

  // The press and, open, the well under it. `fresh` is a first drawing, which keeps to
  // the three-word least; after a mark the list only shrinks.
  function drawTaught(row, list, fresh) {
    var body = document.getElementById("try-next");
    if (!body || oneCard.row !== row) return;
    var press = body.querySelector(".rc-words-press");
    var well = document.getElementById("rc-words");
    if (press) press.remove();
    if (well) well.remove();
    if (!list.length || (fresh && list.length < PRETEACH_LEAST)) return;
    press = el("button", "btn text small rc-words-press");
    press.type = "button";
    press.setAttribute("aria-controls", "rc-words");
    press.setAttribute("aria-expanded", oneCard.wordsOpen ? "true" : "false");
    press.appendChild(document.createTextNode(t("reader.preread.words-to-know-first", "Words to know first") + " "));
    press.appendChild(el("span", "rc-words-n", String(list.length)));
    press.appendChild(chevron());
    well = el("div", "rc-words");
    well.id = "rc-words";
    well.hidden = !oneCard.wordsOpen;
    var rows = el("ol");
    list.forEach(function (word) {
      var item = el("li");
      item.setAttribute("tabindex", "0");
      item.setAttribute("role", "button");
      item.setAttribute("aria-haspopup", "dialog");
      item.setAttribute("data-lemma", word.lemma);
      var head = el("bdi", "w-he", word.lemma);
      head.setAttribute("lang", cardAsk.code || "he");
      head.setAttribute("dir", "auto");
      item.appendChild(head);
      var means = el("span", "w-means", word.meaning);
      means.setAttribute("lang", words.language || "en");
      item.appendChild(means);
      var times = el("span", "w-times", word.count + "\u00d7");
      times.setAttribute("aria-label", timesSaid(word.count));
      item.appendChild(times);
      var open = function () {
        openTaught(row, item, word);
      };
      item.addEventListener("click", open);
      item.addEventListener("keydown", function (event) {
        if (event.key !== "Enter" && event.key !== " ") return;
        event.preventDefault();
        open();
      });
      rows.appendChild(item);
    });
    well.appendChild(rows);
    well.appendChild(el("p", "rc-quiet", t("home.card.words.tap", "Tap a word to mark it.")));
    press.addEventListener("click", function () {
      oneCard.wordsOpen = !oneCard.wordsOpen;
      press.setAttribute("aria-expanded", oneCard.wordsOpen ? "true" : "false");
      well.hidden = !oneCard.wordsOpen;
    });
    var presses = body.querySelector(".rc-presses");
    body.insertBefore(press, presses);
    body.insertBefore(well, presses);
  }

  // The word's card, as Your Words opens it (`lists.js`). A level said there is the
  // reader's mark; known or ignored takes the word off this list.
  function openTaught(row, item, word) {
    var lists = window.TargumLists;
    if (!lists || !lists.openWord) return;
    var open = document.querySelectorAll("#rc-words li.is-open");
    for (var n = 0; n < open.length; n++) open[n].classList.remove("is-open");
    item.classList.add("is-open");
    lists.openWord(item, {
      lemma: word.lemma,
      meaning: word.meaning,
      count: word.count,
      into: word.into,
      language: cardAsk.code || "he",
      beside: item.closest ? item.closest(".home-side") : null,
      onStatus: function (status) {
        item.classList.remove("is-open");
        if (status !== KNOWN_STEP && status !== IGNORED_STEP) return;
        var left = unsettled(oneCard.taught[pickKey(row)]);
        drawTaught(row, left, false);
        var next = document.querySelector("#rc-words li") || document.querySelector("#try-next .rc-words-press") || document.querySelector("#try-next .rc-open");
        if (next && next.focus) next.focus();
      },
      onClose: function () {
        item.classList.remove("is-open");
      },
    });
  }

  /* Easier and Harder on any pick (design.md §12, "Home's one card offers the words to
     learn first, and a pick moves easier or harder", 2026-11-05; targum-internal#615):
     two small outline presses on the share line, beside the figure they move. Easier
     takes the next pick above this share and Harder the next below, within the topic
     chosen; Harder walks on under the floor, as the reader's own press. The pick left is
     a suggestion set aside, as Something else's is. With nothing left that way the pick
     stays and the card says so. */
  function stepPresses(row, share) {
    var group = el("span", "rc-step");
    group.setAttribute("role", "group");
    group.setAttribute("aria-label", t("home.card.known-short", "{n}% known", { n: share }));
    [
      ["easier", t("home.card.step.easier", "Easier")],
      ["harder", t("home.card.step.harder", "Harder")],
    ].forEach(function (one) {
      var press = el("button", "btn ghost outline small rc-step-" + one[0], one[1]);
      press.type = "button";
      press.addEventListener("click", function () {
        stepPick(row, one[0], share);
      });
      group.appendChild(press);
    });
    return group;
  }

  function stepPick(row, way, share) {
    var presses = document.querySelectorAll("#try-next .rc-step .btn");
    for (var n = 0; n < presses.length; n++) presses[n].disabled = true;
    var id = row && row.id ? String(row.id) : "";
    // Only what is finished or under Continue, and the pick itself, are left out: a walk
    // may come back to a pick it passed.
    var body = {
      language: cardAsk.code,
      step: way,
      from: share,
      topics: oneCard.chip ? [oneCard.chip] : [],
      skip: id ? [id] : [],
      done: cardAsk.skip.concat(id ? [id] : []),
    };
    if (oneCard.medium) body.medium = oneCard.medium;
    if (oneCard.length) body.length = oneCard.length;
    askWith("/find", body)
      .then(function (got) {
        if (oneCard.row !== row) return;
        if (got && typeof got.left === "number") oneCard.left = got.left;
        if (got && got.pick) {
          if (id && cardAsk.aside.indexOf(id) < 0) cardAsk.aside.push(id);
          suggestNote("aside", row);
          drawPick(got.pick);
          var again = document.querySelector("#try-next .rc-step-" + way);
          if (again && !again.disabled) again.focus();
          return;
        }
        stepSaid(row, way, way === "easier"
          ? ownLine("home.card.easier-none") || (got && got.message) || t("home.card.easier-none", "Nothing easier fits yet.")
          : ownLine("home.card.harder-none") || (got && got.message) || t("home.card.harder-none", "No other new text is close yet."));
      })
      .catch(function () {
        if (oneCard.row !== row) return;
        stepSaid(row, way, t("home.card.suggest-failed", "We couldn't find one for you just now."));
      });
  }

  // The pick stays, and a line under its presses says why nothing moved.
  function stepSaid(row, way, said) {
    drawPick(row);
    var body = document.getElementById("try-next");
    var presses = body && body.querySelector(".rc-presses");
    if (!presses) return;
    var line = el("p", "rc-status", said);
    line.setAttribute("role", "status");
    presses.parentNode.insertBefore(line, presses.nextSibling);
    var tried = body.querySelector(".rc-step-" + way);
    if (tried && tried.focus) tried.focus();
  }

  function drawPick(row, first) {
    if (first !== undefined) oneCard.first = !!first;
    first = oneCard.first;
    cardLabel(row, first);
    var already =
      !!row &&
      !row.find &&
      (continuing.entries.indexOf(String(row.id)) >= 0 ||
        continuing.folders.some(function (folder) {
          var to = String(row.reader || "");
          return to.indexOf("/reader/" + encodeURIComponent(folder) + "/") >= 0 || to.indexOf("/reader/" + folder + "/") >= 0;
        }));
    if (!row || !row.id || already) {
      oneCard.row = null;
      // A line and a press, never a bare heading (beta review LIB-H03, 2026-11-03): the
      // body held Read, Something else and Topic, and hiding it left none of them.
      if (already) return drawSaid(t("home.card.already", "Our pick is one you're already reading, under Continue."), "topic");
      return drawNone(null);
    }
    var body = cardBody();
    if (!body) return;
    oneCard.row = row;
    if (row.find && oneCard.shown.indexOf(String(row.id)) < 0) oneCard.shown.push(String(row.id));
    if (row.harder && oneCard.harder.indexOf(String(row.id)) < 0) oneCard.harder.push(String(row.id));
    var parts = pickBlock(row);
    // The show first, under the title, where it is one (targum-internal#691).
    var heard = heardFind(row) ? sourceLine(row, "rc-source is-show") : null;
    if (heard) parts.what.appendChild(heard);
    var share = percentOf(row);
    // Our estimate shows on the first pick too: it is what the line above the card
    // promises, and a reader with no marks has it (David, 2026-11-03).
    var estimated = estimatedOf(row);
    // A scene says its share too, as any first pick does (design.md §12, 2026-11-04):
    // "Start here" drew its title alone (#695).
    if (share && (row.harder || estimated || row.scene || !first)) {
      var known = el("div", "rc-known-row");
      known.appendChild(shareLine({ name: "rc-known" }, share, estimated));
      known.appendChild(stepPresses(row, share));
      parts.what.appendChild(known);
    }
    // And a scene its one line, what it is and how long (2026-10-27).
    var facts = factsOf(row);
    if (facts) parts.what.appendChild(el("p", "home-card-facts", facts));
    var from = heard ? null : sourceLine(row, "rc-source");
    if (from) parts.what.appendChild(from);
    if (row.find && row.credits) {
      parts.what.appendChild(el("p", "rc-credits", tn("home.find.uses-credits", row.credits, "Uses {n} credit", "Uses {n} credits")));
    }
    body.appendChild(parts.pick);
    var presses = el("div", "rc-presses");
    var how = verbOf(row);
    var verb =
      how === "watch"
        ? t("home.card.watch", "Watch")
        : how === "listen"
          ? t("home.card.listen", "Listen")
          : t("home.card.read", "Read");
    var open;
    if (row.find) {
      open = el("button", "btn filled rc-open", verb);
      open.type = "button";
      open.addEventListener("click", function () {
        openPick(row);
      });
    } else {
      open = el("a", "btn filled rc-open", verb);
      open.href = keyed(row.reader || "/open/" + encodeURIComponent(row.id));
      open.addEventListener("click", function () {
        suggestOpened(row);
      });
    }
    presses.appendChild(open);
    // A text press in the primary: muted grey was the only press on the desk that did
    // not look like one (§9, §13; #695).
    var other = el("button", "btn text rc-else", t("home.try.else", "Something else"));
    other.type = "button";
    other.addEventListener("click", function () {
      nextPick(row);
    });
    presses.appendChild(other);
    presses.appendChild(topicPress(false));
    body.appendChild(presses);
    topicsField(body);
    leftLine(body);
    suggestShown(row);
    refreshMore();
    if (oneCard.taughtFor !== pickKey(row)) {
      oneCard.taughtFor = pickKey(row);
      oneCard.wordsOpen = false;
    }
    preteach(row, share);
  }

  // Something else: the shelf's next best while it has one and no topic is chosen, and
  // after that the pool of finds, then the web.
  function nextPick(row) {
    if (row && row.id && cardAsk.aside.indexOf(String(row.id)) < 0) cardAsk.aside.push(String(row.id));
    if (row) suggestNote("aside", row);
    // Something else on a harder pick: the next nearest miss.
    if (row && row.harder) return askHarder();
    if (filtered() || cardAsk.spent || (row && row.find)) {
      askFind(filters());
      return;
    }
    var code = cardAsk.code;
    askWith("/suggest", { language: code, skip: cardAsk.skip.concat(cardAsk.aside), instead_of: row && row.id })
      .then(function (got) {
        if (code !== suggesting) return;
        var next = got && got.suggestion;
        if (!next || !next.id || next.find) {
          // The shelf has nothing more of its own: the pool and the web take over.
          cardAsk.spent = true;
          if (next && next.find && oneCard.shown.indexOf(String(next.id)) < 0) return drawPick(next);
          return askFind({});
        }
        drawPick(next);
        var again = document.querySelector("#try-next .rc-else");
        if (again) again.focus();
      })
      .catch(function () {});
  }

  function askFind(extra) {
    var body = { language: cardAsk.code, skip: oneCard.shown.slice() };
    Object.keys(extra || {}).forEach(function (key) {
      body[key] = extra[key];
    });
    // Beside every ask, what the harder press would send, so an empty answer can name
    // the text it would open (`nearest`).
    if (!body.harder) body.near = harderBody();
    // With a filter chosen the shelf's own texts are asked too, less what is finished,
    // under Continue or set aside.
    if (!body.done && filtered()) body.done = cardAsk.skip.concat(cardAsk.aside);
    // A retry asks again; it is not a second press.
    var again = {};
    Object.keys(body).forEach(function (key) {
      if (key !== "pressed") again[key] = body[key];
    });
    oneCard.lastAsk = again;
    var host = cardBody();
    if (host) {
      var looking = el("p", "rc-says", t("home.card.looking", "Looking…"));
      looking.setAttribute("role", "status");
      host.appendChild(looking);
    }
    return askWith("/find", body)
      .then(answered)
      .catch(function () {
        drawSaid(t("home.card.failed", "We couldn't search the web just now."), "again");
      });
  }

  /* Show me something harder (David, 2026-11-02; design.md §12): only where the card
     found nothing at the reader's level. The nearest text under the floor, on the topic
     chosen or the reader's own, from the shelf and the finds already pooled; never a look
     on the web. Something else on it walks to the next nearest miss. */
  function harderBody() {
    var body = {
      topics: oneCard.chip ? [oneCard.chip] : [],
      skip: oneCard.shown.concat(oneCard.harder).slice(-200),
      done: cardAsk.skip.concat(cardAsk.aside),
    };
    if (oneCard.medium) body.medium = oneCard.medium;
    if (oneCard.length) body.length = oneCard.length;
    return body;
  }
  function askHarder() {
    var body = harderBody();
    body.harder = true;
    return askFind(body);
  }

  // The floor the empty card states, from the server (`choose.FLOOR`).
  function floorPercent() {
    var said = document.body ? Number(document.body.getAttribute("data-floor")) : NaN;
    return said > 0 ? said : 90;
  }
  // Nothing at the reader's level (David, 2026-11-02; design.md §12): where things stand,
  // and the press that opens the nearest text under the floor, named by its share known.
  function drawNone(got) {
    // Nothing fits, so nothing is offered as fitting under it either (#695).
    hideMore();
    var said = (got && got.message) || t("home.card.none", "No new text is {n}% known for you yet.", { n: floorPercent() });
    drawSaid(said, "topic", (got && got.nearest) || null);
  }

  /* The page's own line for a key, where its catalogue has one, and "" where it has not
     (an English page carries none). A sentence the server sends is in the server's
     catalogue, which can lag the page's: the find card's cap and failed look reached a
     Russian reader in English while the page held both in Russian (MSG-04, 2026-11-03).
     So the page's own keyed line wins, and the server's stands in where it has none. */
  function ownLine(key) {
    var probe = "\u0000";
    var said = t(key, probe);
    return said === probe ? "" : said;
  }

  function answered(got) {
    if (!got) return drawSaid(t("home.card.failed", "We couldn't search the web just now."), "again");
    if (typeof got.left === "number") oneCard.left = got.left;
    if (got.pick) return drawPick(got.pick);
    if (got.search) {
      oneCard.look = got.search;
      if (got.stage === "done") return drawNone(got);
      drawWeb(got);
      return follow(got.search, 0);
    }
    if (got.why === "reader") return drawSaid(ownLine("home.card.cap") || got.message || t("home.card.cap", "That's today's 3 web searches. More tomorrow."), "topic");
    if (got.why === "harder") return drawSaid(got.message || t("home.card.harder-none", "No other new text is close yet."), "topic");
    return drawNone(got);
  }

  function follow(id, asked) {
    window.setTimeout(function () {
      if (oneCard.look !== id) return;
      askWith("/find", { search: id, language: cardAsk.code, near: harderBody() })
        .then(function (got) {
          if (oneCard.look !== id || !got) return;
          if (typeof got.left === "number") oneCard.left = got.left;
          if (got.stage === "done") {
            oneCard.look = "";
            if (got.pick) return drawPick(got.pick);
            return drawNone(got);
          }
          if (got.stage === "failed") {
            oneCard.look = "";
            return drawSaid(ownLine("home.card.failed") || got.error || t("home.card.failed", "We couldn't search the web just now."), "again");
          }
          if (got.stage === "stopped") return;
          drawWeb(got);
          if (asked + 1 < FIND_STEPS_MOST) follow(id, asked + 1);
        })
        .catch(function (error) {
          if (oneCard.look !== id) return;
          // The look is gone (a restart or a deploy in the middle of it): the server says
          // 404, and polling on for three minutes froze the card on "Looking on the web."
          // with no line and no press (beta review LIB-R03, 2026-11-03).
          if (error && error.message === "404") {
            oneCard.look = "";
            return drawSaid(t("home.card.look-gone", "We lost that search. Try again."), "again");
          }
          if (asked + 1 < FIND_STEPS_MOST) return follow(id, asked + 1);
          oneCard.look = "";
          drawSaid(t("home.card.failed", "We couldn't search the web just now."), "again");
        });
    }, FIND_STEP_MS);
  }

  // The look, step by step as the server says it (never on a timer of the page's own).
  function drawWeb(state) {
    var body = cardBody();
    if (!body) return;
    var says = el("p", "rc-says", t("home.card.web", "Looking on the web."));
    says.setAttribute("role", "status");
    body.appendChild(says);
    var order = ["searching", "reading", "checking"];
    var at = Math.max(0, order.indexOf(state.stage));
    var steps = el("ol", "rc-steps");
    [
      t("home.card.web.searching", "Searching"),
      state.pages ? t("home.card.web.reading", "Reading {n} pages", { n: state.pages }) : t("home.card.web.reading-some", "Reading pages"),
      t("home.card.web.checking", "Counting the words you know"),
    ].forEach(function (said, index) {
      var step = el("li", index < at ? "done" : index === at ? "now" : "");
      var dot = el("span", "dot");
      dot.appendChild(tick());
      step.appendChild(dot);
      step.appendChild(document.createTextNode(said));
      steps.appendChild(step);
    });
    body.appendChild(steps);
    var foot = el("div", "rc-web-foot");
    foot.appendChild(el("p", "home-card-facts", t("home.card.web.time", "About 30 seconds.")));
    var stop = el("button", "btn ghost outline small rc-stop", t("home.card.stop", "Stop"));
    stop.type = "button";
    stop.addEventListener("click", function () {
      var id = oneCard.look;
      oneCard.look = "";
      // Stop puts the last pick back; with none, the card says nothing fits, and names
      // the nearest text under the floor once the Stop's answer says which.
      if (oneCard.row) {
        if (id) askWith("/find", { stop: id }).catch(function () {});
        return drawPick(oneCard.row);
      }
      if (!id) return drawNone(null);
      askWith("/find", { stop: id, language: cardAsk.code, near: harderBody() })
        .then(drawNone)
        .catch(function () {
          drawNone(null);
        });
    });
    foot.appendChild(stop);
    body.appendChild(foot);
  }

  // A sentence in the pick's place, and its one press: a topic, or try again. Where it
  // says nothing fits and a text under the floor is there (`nearest`), the press that
  // opens it sits beside Topic, saying how much of it is known: "Read one at 78% known".
  function drawSaid(said, press, nearest) {
    var body = cardBody();
    if (!body) return;
    body.appendChild(el("p", "rc-says", said));
    var presses = el("div", "rc-presses");
    if (press === "again") {
      var again = el("button", "btn tonal rc-again", t("home.card.again", "Try again"));
      again.type = "button";
      var retry = oneCard.retry;
      oneCard.retry = null;
      again.addEventListener("click", function () {
        if (retry) return retry();
        askFind(oneCard.lastAsk || {});
      });
      presses.appendChild(again);
      body.appendChild(presses);
      return;
    }
    presses.appendChild(topicPress(true));
    var near = nearest ? percentOf(nearest) : 0;
    if (near) {
      var how = verbOf(nearest);
      // Nothing under the floor on the topic chosen: the nearest on any topic, and the
      // press says so (David, 2026-11-03; design.md §12).
      var any = nearest.any_topic === true;
      var label =
        how === "watch"
          ? any
            ? t("home.card.harder.watch-any", "Watch one at {n}% known (any topic)", { n: near })
            : t("home.card.harder.watch", "Watch one at {n}% known", { n: near })
          : how === "listen"
            ? any
              ? t("home.card.harder.listen-any", "Listen to one at {n}% known (any topic)", { n: near })
              : t("home.card.harder.listen", "Listen to one at {n}% known", { n: near })
            : any
              ? t("home.card.harder.read-any", "Read one at {n}% known (any topic)", { n: near })
              : t("home.card.harder.read", "Read one at {n}% known", { n: near });
      var up = el("button", "btn ghost rc-harder", label);
      up.type = "button";
      up.addEventListener("click", function () {
        oneCard.open = false;
        askHarder();
      });
      presses.appendChild(up);
    }
    body.appendChild(presses);
    topicsField(body);
  }

  // Read on a find: the press is this tap, and the reader opens by itself once it is ready.
  function openPick(row) {
    var body = cardBody();
    if (!body) return;
    var parts = pickBlock(row);
    var facts = factsOf(row);
    if (facts) parts.what.appendChild(el("p", "home-card-facts", facts));
    var said = el("p", "rc-status", t("home.card.getting", "We're getting it ready."));
    said.setAttribute("role", "status");
    parts.what.appendChild(said);
    body.appendChild(parts.pick);
    askWith("/finds/" + encodeURIComponent(row.find) + "/open", {})
      .then(function (got) {
        if (got && got.pressed && got.id) {
          suggestOpened(row);
          if (window.TargumBuilding && window.TargumBuilding.ask) window.TargumBuilding.ask();
          return waitForFind(got.id, said, row);
        }
        if (got && got.confirm) {
          suggestOpened(row);
          window.location.href = keyed(got.confirm);
          return;
        }
        throw new Error("not opened");
      })
      .catch(function () {
        said.textContent = t("home.find.failed", "We couldn't open that one. Try again, or choose Something else.");
        var presses = el("div", "rc-presses");
        var other = el("button", "btn text rc-else", t("home.try.else", "Something else"));
        other.type = "button";
        other.addEventListener("click", function () {
          nextPick(row);
        });
        presses.appendChild(other);
        body.appendChild(presses);
      });
  }

  function drawHow(code) {
    var says = document.getElementById("rc-how-says");
    if (!says) return;
    var name = (window.TARGUM_LANGUAGES || {})[code] || code;
    says.textContent = t(
      "home.card.how.says",
      "We look for {language} written for native speakers where you already know 90% of the words. You pick up the rest from context.",
      { language: name }
    );
  }

  /* More that fit you: three to six library texts at the reader's level, each with its
     share known and its kind. None at all where fewer than three fit. They answer the
     card's own question (design.md §12, "Home's one card finds what fits you"): its
     filter, and never the pick on show. They went on listing videos under Texts and the
     pick Harder had just drawn as their first row (#695). `more.key` is the filter the
     rows were asked with; a filter that moves asks again. */
  var more = { rows: [], key: "" };
  function moreKey() {
    return [oneCard.medium || "", oneCard.length || "", oneCard.chip || ""].join("|");
  }
  function hideMore() {
    var host = document.getElementById("more-fit");
    if (host) host.hidden = true;
  }
  function refreshMore() {
    var key = moreKey();
    if (more.key === key) return drawMore(more.rows);
    more = { rows: [], key: key };
    hideMore();
    // A topic: the library's texts carry none, so none are said to fit it.
    if (oneCard.chip) return;
    var body = { more_fit: true, language: cardAsk.code, done: cardAsk.skip.concat(cardAsk.aside) };
    if (oneCard.medium) body.medium = oneCard.medium;
    if (oneCard.length) body.length = oneCard.length;
    askWith("/find", body)
      .then(function (got) {
        if (more.key !== key) return;
        more.rows = (got && got.more) || [];
        if (oneCard.row) drawMore(more.rows);
      })
      .catch(function () {});
  }
  function drawMore(rows) {
    var host = document.getElementById("more-fit");
    var list = document.getElementById("more-rows");
    if (!host || !list) return;
    list.textContent = "";
    var showing = oneCard.row && oneCard.row.id ? String(oneCard.row.id) : "";
    rows = (rows || []).filter(function (row) {
      return row && row.id && String(row.id) !== showing && continuing.entries.indexOf(String(row.id)) < 0;
    });
    if (rows.length < 3) {
      host.hidden = true;
      return;
    }
    rows.slice(0, 6).forEach(function (row) {
      var item = el("li");
      var link = el("a");
      link.href = keyed(row.reader || "/open/" + encodeURIComponent(row.id));
      link.addEventListener("click", function () {
        suggestOpened(row);
      });
      var reader = { id: row.id, entry: row.id, title: row.title, language: row.language || "he", kind: row.kind, register: row.register, drawn: row.drawn };
      link.appendChild(coverFor(reader, row.title, row.language));
      var what = el("span", "more-what");
      var title = el("bdi", "more-title", row.title);
      title.setAttribute("lang", row.language || "he");
      title.setAttribute("dir", "auto");
      what.appendChild(title);
      var share = percentOf(row);
      var facts = el("span", "more-facts");
      if (share) {
        facts.appendChild(shareLine({ tag: "span", name: "more-share" }, share, estimatedOf(row)));
        facts.appendChild(document.createTextNode(" · "));
      }
      facts.appendChild(document.createTextNode(kindWord({ kind: row.kind, video: row.video })));
      what.appendChild(facts);
      link.appendChild(what);
      item.appendChild(link);
      // Beside the row's link, never inside it: a link in a link is no link at all.
      var from = sourceLine(row, "more-source");
      if (from) item.appendChild(from);
      list.appendChild(item);
    });
    host.hidden = false;
  }

  (function howPress() {
    var press = document.getElementById("rc-how-press");
    var how = document.getElementById("rc-how");
    if (!press || !how) return;
    press.addEventListener("click", function () {
      var open = press.getAttribute("aria-expanded") !== "true";
      press.setAttribute("aria-expanded", open ? "true" : "false");
      how.hidden = !open;
    });
  })();

  /* --- what differs by language (the language boards, P4 2026-10-09) ------------------ */

  /* The upload says the language it is for (board RuHome: "Upload something in
     Russian"); Hebrew, the one the product began with, keeps "to read" (board Main). Each
     language its own sentence, so Russian can say it in its own grammar. */
  function dressUpload(code) {
    var head = document.getElementById("upload-head");
    var says = document.getElementById("upload-says");
    if (!head || !says) return;
    var heads = {
      he: t("home.upload.head", "Upload something to read"),
      ru: t("home.upload.head.ru", "Upload something in Russian"),
      fr: t("home.upload.head.fr", "Upload something in French"),
      it: t("home.upload.head.it", "Upload something in Italian"),
      yi: t("home.upload.head.yi", "Upload something in Yiddish"),
      arc: t("home.upload.head.arc", "Upload something in Aramaic"),
    };
    head.textContent = heads[code] || heads.he;
    // Yiddish is mostly brought from paper (board YiHome).
    says.textContent =
      code === "yi"
        ? t("home.upload.says.yi", "A link, a file, or a photo of a page. Letters, songs and old newspapers all work, in YIVO spelling or not.")
        : t("home.upload.says", "Paste a link, drop a file, or bring a post");
  }

  /* A note card beside Continue, for the two languages whose boards draw one. A language
     the library has nothing in says so plainly, where the suggestion would stand (board
     YiHome); Aramaic says where its words are met (board ArcHome). */
  function drawNote(code, libraryHasIt) {
    var host = document.getElementById("home-note");
    if (!host) return;
    host.textContent = "";
    host.hidden = true;
    host.removeAttribute("data-kind");
    var name = (window.TARGUM_LANGUAGES || {})[code] || code;
    if (libraryHasIt === false) {
      host.setAttribute("data-kind", "empty");
      host.appendChild(el("h2", "section-title home-note-head", t("home.note.empty.head", "The library has no {language} texts yet", { language: name })));
      host.appendChild(
        el(
          "p",
          "home-note-says",
          t(
            "home.note.empty.says",
            "Everything you read in {language} starts as something you bring. When the library has {language} texts, they appear in the Library by level, like every other language.",
            { language: name }
          )
        )
      );
      host.hidden = false;
      return;
    }
    if (code === "arc") {
      host.setAttribute("data-kind", "arc");
      host.appendChild(el("p", "home-label", t("home.note.arc.label", "Also")));
      host.appendChild(
        el(
          "p",
          "home-note-says",
          t(
            "home.note.arc.says",
            "Onkelos sits beside every verse in the Hebrew Torah readers. What you mark there goes onto this Aramaic list, never your Hebrew one."
          )
        )
      );
      var open = el("a", "try-open", t("home.note.arc.open", "Open this week’s portion with Onkelos"));
      open.href = keyed("/parasha");
      host.appendChild(open);
      host.hidden = false;
    }
  }

  /* The language the last suggestion was asked in. A switch from Hebrew to French asks
     again, and the Hebrew answer arriving after the French one put a Hebrew text on the
     French home (David, 2026-10-10); an answer for a language no longer shown is dropped. */
  var suggesting = "";
  // The texts Continue is showing, so the suggestion under it is never one of them: it
  // offered the very article Continue led with, only finished texts being skipped (QA
  // 2026-10-11). By catalogue entry, and by folder for a row that came another way.
  var continuing = { entries: [], folders: [] };
  function suggest(code, readers, first, cards) {
    suggesting = code;
    continuing = { entries: [], folders: [] };
    (cards || []).forEach(function (card) {
      var reader = card && card.reader;
      if (!reader) return;
      if (reader.entry) continuing.entries.push(String(reader.entry));
      if (reader.name) continuing.folders.push(String(reader.name));
    });
    var skip = finished(readers);
    suggestFinished(readers);
    continuing.entries.forEach(function (entry) {
      if (skip.indexOf(entry) < 0) skip.push(entry);
    });
    cardAsk = { code: code, skip: skip.slice(), aside: [], spent: false };
    if (ONE_CARD) {
      oneCard.shown = [];
      oneCard.chip = "";
      oneCard.chipLabel = "";
      oneCard.medium = "";
      oneCard.length = "";
      oneCard.chips = null;
      oneCard.open = false;
      oneCard.look = "";
      drawHow(code);
    }
    if (ONE_CARD) {
      // While the first ask is out, the card says so (beta review LIB-H03, 2026-11-03).
      var host = cardBody();
      if (host) {
        var looking = el("p", "rc-says", t("home.card.looking", "Looking…"));
        looking.setAttribute("role", "status");
        host.appendChild(looking);
      }
    }
    var asked = ONE_CARD
      ? askWith("/suggest", { language: code, skip: skip, more: true })
      : askWith("/suggest", { language: code, skip: skip });
    asked
      .then(function (got) {
        if (code !== suggesting) return;
        // What More holds is the first ask's, with no filter; the pick drawn next draws it.
        if (ONE_CARD) more = { rows: (got && got.more) || [], key: moreKey() };
        drawTry(got && got.suggestion, first);
        drawNote(code, got ? got.library : undefined);
      })
      .catch(function () {
        if (code !== suggesting) return;
        drawNote(code, undefined);
        if (!ONE_CARD) return drawTry(null, first);
        // The ask failed: a line and Try again, which asks the same again (LIB-H03).
        cardLabel(null, first);
        oneCard.retry = function () {
          suggest(code, readers, first, cards);
        };
        drawSaid(t("home.card.suggest-failed", "We couldn't find one for you just now."), "again");
      });
  }

  /* --- Today (targum-internal#777, step 3) ---------------------------------------------

     Over Continue, what a daily learner reads today in the language the menu is on:
     Hebrew's portion, Nach Yomi, Mishnah Yomit and Tehillim; Aramaic's Daf Yomi and the
     week's Onkelos. `/today` says what each is today and where it opens (`today.py`); a
     language with no cycle has no strip. Asked once a language and kept for the visit. */
  var TODAY_IN = { he: true, arc: true };
  var todayIn = {};
  function todayName(id) {
    return {
      parasha: t("home.today.parasha", "Weekly portion"),
      "nach-yomi": t("home.today.nach-yomi", "Nach Yomi"),
      "mishna-yomi": t("home.today.mishna-yomi", "Mishnah Yomit"),
      tehillim: t("home.today.tehillim", "Tehillim"),
      "daf-yomi": t("home.today.daf-yomi", "Daf Yomi"),
      onkelos: t("home.today.onkelos", "This week's Onkelos"),
    }[id] || "";
  }
  function todayCard(one) {
    var item = el("li", "today-item");
    var link = el("a", "card today-card");
    link.href = keyed(one.href || "/");
    link.setAttribute("data-today", one.id);
    link.appendChild(el("span", "today-name", todayName(one.id)));
    if (one.saidHebrew) {
      var hebrew = el("bdi", "today-hebrew", one.saidHebrew);
      hebrew.setAttribute("lang", "he");
      hebrew.setAttribute("dir", "rtl");
      link.appendChild(hebrew);
    } else {
      var name = el("bdi", "today-hebrew", one.hebrew || "");
      name.setAttribute("lang", "he");
      name.setAttribute("dir", "rtl");
      link.appendChild(name);
    }
    if (one.said) {
      var said = el("bdi", "today-said", one.said);
      said.setAttribute("dir", "auto");
      link.appendChild(said);
    }
    // Today's daf where the shelf does not have it yet: the press opens what it has.
    if (one.later) link.appendChild(el("span", "today-later", t("home.today.daf-later", "Only Berakhot 2a is here so far")));
    item.appendChild(link);
    return item;
  }
  function schedule() {
    try {
      return localStorage.getItem("targum:schedule") === "israel" ? "israel" : "diaspora";
    } catch (e) {
      return "diaspora";
    }
  }
  function drawToday(code) {
    var host = document.getElementById("today");
    var list = document.getElementById("today-items");
    if (!host || !list) return;
    if (!TODAY_IN[code]) {
      host.hidden = true;
      list.textContent = "";
      return;
    }
    if (!todayIn[code]) {
      todayIn[code] = ask("/today?language=" + encodeURIComponent(code) + "&schedule=" + schedule()).catch(function () {
        return null;
      });
    }
    todayIn[code].then(function (got) {
      if (shownCode !== code) return;
      var items = (got && got.items) || [];
      list.textContent = "";
      items.forEach(function (one) {
        if (todayName(one.id)) list.appendChild(todayCard(one));
      });
      host.hidden = !list.children.length;
    });
  }

  /* --- Your path (targum-internal#777, step 4) -----------------------------------------

     In place of One to try next, where the language has a ladder (`path.py`): the set the
     reader is on, how much of it they have read, the next text in it, what comes after,
     and their level. Hebrew has two paths, Biblical and Modern, and shows both. A
     language with no ladder keeps its one card. */
  var CEFR_ORDER = ["A1", "A2", "B1", "B2", "C1", "C2"];
  function cefrRank(cefr) {
    return CEFR_ORDER.indexOf(String(cefr || "").replace("+", ""));
  }
  //: The scenes are behind a reader from gimel, B1, as home's card has them (`PAST_THE_SCENES`).
  var SCENES_UNTIL = cefrRank("B1");

  /* Where a reader stands on one path: the step they are on, the first text in it they
     have not finished, how many of its texts they have, and the step after. `finished` is
     the catalogue ids the reader has finished; `level` their measured level, or null.
     A set they have finished is passed; a level below theirs is passed; the scenes are
     passed from B1. `done` is true when nothing is left. */
  function pathNext(path, finished, level) {
    var have = {};
    (finished || []).forEach(function (id) {
      have[id] = true;
    });
    var rank = level && level.cefr ? cefrRank(level.cefr) : -1;
    var steps = (path && path.steps) || [];
    for (var n = 0; n < steps.length; n++) {
      var step = steps[n];
      if (step.kind === "level") {
        if (rank >= 0 && cefrRank(step.level) < rank) continue;
        return { step: step, next: null, read: 0, of: 0, after: steps[n + 1] || null, done: false };
      }
      if (step.id === "scenes" && rank >= SCENES_UNTIL) continue;
      var members = step.members || [];
      var read = members.filter(function (one) {
        return have[one.id];
      }).length;
      var next = null;
      for (var m = 0; m < members.length; m++) {
        if (!have[members[m].id]) {
          next = members[m];
          break;
        }
      }
      if (next) return { step: step, next: next, read: read, of: members.length, after: steps[n + 1] || null, done: false };
    }
    return { step: null, next: null, read: 0, of: 0, after: null, done: true };
  }

  function pathName(id) {
    return {
      biblical: t("home.path.biblical", "Biblical Hebrew"),
      modern: t("home.path.modern", "Modern Hebrew"),
      aramaic: t("home.path.aramaic", "From Onkelos to the daf"),
    }[id] || "";
  }
  function stepName(step) {
    if (!step) return "";
    if (step.kind === "level") return t("home.path.level-step", "Texts at {level}", { level: step.level });
    return step.name || step.title || "";
  }
  /* Where a step opens when it is not opened as a playlist: the Library's door that holds
     it, or its list at a level. */
  function stepHref(step) {
    if (step.kind === "level") return "/library#see/level/" + step.level;
    if (step.id === "scenes") return "/library#see/kind/dialogue";
    if (/^(bible-|torah$|neviim$|ketuvim$)/.test(step.id)) return "/library#bm/tanakh";
    if (step.id === "aramaic-prayers") return "/library#see/door/prayers";
    if (/^daniel-/.test(step.id)) return "/library#see/door/daniel";
    if (/^(talmud-|daf-)/.test(step.id)) return "/library#see/door/talmud";
    return "/library#see/door/targumim";
  }
  /* A set of targum's opens as the reader's playlist, at the text that is next, as the
     Library's set card opens it; anything else, or a set the box cannot open, goes to the
     Library where it stands. Opening a set spends nothing. */
  function openStep(press, step, next) {
    var fallback = keyed(stepHref(step));
    if (!step.swipe) {
      window.location.href = fallback;
      return;
    }
    press.disabled = true;
    askWith("/playlists/targum/" + encodeURIComponent(step.id), {})
      .then(function (answer) {
        var items = ((answer && answer.items) || []).filter(function (one) {
          return one.open;
        });
        var at = items.filter(function (one) {
          return next && one.entry === next.id;
        })[0] || items[0];
        if (!answer || answer.error || !at) {
          window.location.href = fallback;
          return;
        }
        var path = at.open;
        window.location.href = keyed(path + (path.indexOf("?") < 0 ? "?" : "&") + "list=" + answer.id + "&at=" + at.position);
      })
      .catch(function () {
        window.location.href = fallback;
      });
  }
  function pathBlock(path, where, first) {
    var block = el("div", "path-row");
    block.setAttribute("data-path", path.id);
    block.appendChild(el("p", "path-name", pathName(path.id)));
    if (where.done) {
      block.appendChild(el("p", "path-said", t("home.path.done", "You've read the whole path.")));
      return block;
    }
    var step = where.step;
    var head = el("p", "path-step");
    head.appendChild(el("span", "path-step-name", stepName(step)));
    if (where.of) {
      head.appendChild(el("span", "path-count", t("home.path.read-of", "{read} of {of} read", { read: where.read, of: where.of })));
    }
    block.appendChild(head);
    if (where.of) {
      var line = el("span", "meter path-bar");
      line.setAttribute("aria-hidden", "true");
      var fill = el("span", "home-fill");
      fill.style.setProperty("--done", String(where.read / where.of));
      line.appendChild(fill);
      block.appendChild(line);
    }
    var go = el("div", "path-go");
    if (where.next) {
      var next = el("p", "path-next");
      next.appendChild(el("span", "path-next-label", t("home.path.next", "Next")));
      var title = el("bdi", "path-next-title", where.next.title);
      title.setAttribute("dir", "auto");
      if (/[\u0590-\u05FF]/.test(where.next.title || "")) {
        title.setAttribute("lang", "he");
        title.setAttribute("dir", "rtl");
      }
      next.appendChild(title);
      go.appendChild(next);
    }
    var press = el("button", "btn " + (first ? "filled" : "tonal") + " path-open", where.next ? t("home.path.read", "Read") : t("home.path.open", "Open"));
    press.type = "button";
    press.addEventListener("click", function () {
      openStep(press, step, where.next);
    });
    go.appendChild(press);
    block.appendChild(go);
    if (where.after) {
      block.appendChild(el("p", "path-after", t("home.path.after", "After this: {name}", { name: stepName(where.after) })));
    }
    return block;
  }
  var pathIn = {};
  function askPath(code) {
    if (!pathIn[code]) {
      pathIn[code] = ask("/path?language=" + encodeURIComponent(code)).catch(function () {
        return null;
      });
    }
    return pathIn[code];
  }
  /* Draws the path for `code` where it has one, and says whether it did: home's one card
     stands where it did not. */
  function drawPath(code, readers, got) {
    var card = document.getElementById("path-card");
    var paths = (got && got.paths) || [];
    var on = !!card && paths.length > 0;
    if (card) card.hidden = !on;
    ["read-card", "more-fit", "try-next"].forEach(function (id) {
      var other = document.getElementById(id);
      if (other && on) other.hidden = true;
    });
    if (!on) return false;
    var level = got.level || null;
    var said = document.getElementById("path-level");
    if (said) {
      said.textContent = "";
      if (level && level.letter) {
        var name = el("bdi", "path-level-letter", String(level.letter).replace(/^([\u05D0-\u05EA])/, "$1׳"));
        name.setAttribute("lang", "he");
        name.setAttribute("dir", "rtl");
        said.appendChild(document.createTextNode(t("home.path.level", "Your level") + " "));
        said.appendChild(name);
        if (level.cefr) said.appendChild(document.createTextNode(" · " + level.cefr));
      } else if (typeof got.known === "number" && got.known > 0) {
        said.textContent = tn("home.path.known", got.known, "You know {n} word", "You know {n} words");
      }
      said.hidden = !said.textContent;
    }
    var host = document.getElementById("path-rows");
    if (!host) return true;
    host.textContent = "";
    var done = finished(readers);
    paths.forEach(function (path, at) {
      host.appendChild(pathBlock(path, pathNext(path, done, level), at === 0));
    });
    return true;
  }

  /* --- the arrival ------------------------------------------------------------------------ */

  /* A reader who has opened nothing and answered nothing is asked the arrival's questions
     first, on their own page (`/welcome`). Hebrew, French and Russian ask them, the three
     with a words check (2026-11-05, targum-internal#631); the page there says the last
     word and sends anybody it has nothing to ask back here. */
  var ARRIVES_IN = ["he", "fr", "ru"];
  function arriving(me, readers, places, code) {
    if (ARRIVES_IN.indexOf(code) < 0) return false;
    try {
      if (window.sessionStorage.getItem(ARRIVAL_OVER)) return false;
    } catch (e) {
      return false;
    }
    var answered = "";
    try {
      answered = localStorage.getItem("targum:arrived") || "";
    } catch (e) {
      answered = "";
    }
    // Answered on this browser, whatever the answers were (`arrival.js`): liking nothing
    // in particular and not being sure are answers too (2026-10-09).
    try {
      if (localStorage.getItem("targum:welcomed")) return false;
    } catch (e) {
      /* no store: the account's answers below still decide */
    }
    var named = me && (me.declared || Object.keys(me.declaredBy || {}).length);
    if (answered || (me && me.signedIn && ((me.interest || []).length || named))) return false;
    if (Object.keys(stored("targum:opened")).length || places.length) return false;
    return !readers.some(function (reader) {
      return !reader.shared;
    });
  }

  /* Whether the arrival may still be asked, on what this browser alone says: false once
     it has said no, as `arriving` would. True where only the account or the shelf could
     say (targum-internal#555): a page that waits on them before showing must still wait. */
  function mayArrive() {
    try {
      if (window.sessionStorage.getItem(ARRIVAL_OVER)) return false;
    } catch (e) {
      return false;
    }
    try {
      if (localStorage.getItem("targum:arrived") || localStorage.getItem("targum:welcomed")) return false;
    } catch (e) {
      /* no store: the account decides */
    }
    return !Object.keys(stored("targum:opened")).length;
  }

  /* --- putting it together ------------------------------------------------------------------ */

  var me = ask("/account/me").catch(function () {
    return null;
  });

  /* Called by `yours.js` once it has the shelf, in the language the menu is on, and again
     each time the menu moves. `readers` is everything of the reader's own and every shared
     text this browser has opened; `building` the builds still running. */
  var first = true;
  /* The account's places and its subscriptions' new items, asked as the page opens
     (targum-internal#484). Neither waits on the shelf, and asked at the first draw they
     made a chain: the account, `/sync`, `/readers`, then these, then `/suggest`, each a
     round trip of its own, about 0.17 s at a phone's 150 ms. Now they are in flight with
     the shelf and usually answered before it. */
  var placed = accountPlaces();
  var brought = ask("/subscriptions/new.json").catch(function () {
    return null;
  });
  // Asked once a language and kept for the visit: `yours.js` draws again every few
  // seconds while something builds, and the series and the suggestion do not move.
  var seriesIn = {};
  var suggestedIn = {};
  var rang = {};
  function draw(code, readers, building) {
    var opened = stored("targum:opened");
    var follow = window.TargumFollow;
    // The account's subscriptions first; signed out, this browser's follows as before.
    if (!seriesIn[code]) {
      seriesIn[code] = brought.then(function (answer) {
        if (answer && answer.signedIn) return [];
        return code === "he" && follow ? follow.list() : [];
      });
    }
    var sawSeries = seriesIn[code];
    return Promise.all([me, placed, sawSeries, brought]).then(function (all) {
      var who = all[0];
      var places = mergePlaces(all[1]);
      // Only from a page a server is behind: off the disk there is no `/welcome`.
      var served = !window.location.protocol || /^https?:$/.test(window.location.protocol);
      if (first && served && arriving(who, readers, places, code)) {
        window.location.replace(keyed("/welcome"));
        return false;
      }
      first = false;
      shownCode = code;
      drawToday(code);
      dressUpload(code);
      var fresh = follow && code === "he" ? follow.fresh(all[2]) : [];
      var mine = ((all[3] && all[3].items) || []).filter(function (item) {
        return shelf.base(item.language) === code;
      });
      var cards = gatherContinue(readers, places, stillLeaving(building), opened, code, CONTINUE_AT_MOST + 1);
      var back = welcomeBack(places, cards);
      if (back) {
        cards = cards.filter(function (card) {
          return card !== back;
        });
        var newest = places.reduce(function (most, place) {
          return Math.max(most, place.at);
        }, 0);
        var dueKey = code + ":" + newest;
        drawWelcome(back, dueKnown[dueKey] || 0);
        if (!(dueKey in dueKnown)) {
          dueSince(code, newest).then(function (due) {
            dueKnown[dueKey] = due;
            if (due > 0) drawWelcome(back, due);
          });
        }
      } else {
        drawWelcome(null);
      }
      cards = cards.slice(0, CONTINUE_AT_MOST);
      drawContinue(cards, fresh, mine);
      // "Nothing here yet" is for a reader who has opened nothing, not one who has
      // finished all they opened: their texts are on the shelf under it.
      var nothing =
        !back &&
        !cards.length &&
        !fresh.length &&
        !mine.length &&
        !gatherContinue(readers, places, [], opened, code, 1, true).length;
      var empty = document.getElementById("first-home");
      if (empty) empty.hidden = !nothing;
      if (suggestedIn[code] !== nothing) {
        suggestedIn[code] = nothing;
        // Your path stands in the one card's place where the language has a ladder; the
        // card is asked for only where it has none (targum-internal#777, step 4).
        askPath(code).then(function (got) {
          if (shownCode !== code) return;
          if (!drawPath(code, readers, got)) suggest(code, readers, nothing, cards);
        });
      } else {
        askPath(code).then(function (got) {
          if (shownCode === code) drawPath(code, readers, got);
        });
      }
      if (mine.length && !rang["subs:" + code]) {
        rang["subs:" + code] = true;
        mine.forEach(function (item) {
          var notices = window.TargumNotices;
          if (!notices || !notices.note) return;
          var name = item.kind === "topic" ? topicName(item.topic) : item.name;
          var line = name + ": " + item.title;
          if (notices.bdi) {
            line = document.createDocumentFragment();
            line.appendChild(notices.bdi(name));
            line.appendChild(document.createTextNode(": "));
            line.appendChild(notices.bdi(item.title));
          }
          notices.note("sub:" + item.subscription + ":" + item.key, line, {
            href: keyed(item.door),
            label: t("home.open", "Open"),
          });
        });
      }
      if (follow && fresh.length && !rang[code]) {
        rang[code] = true;
        fresh.forEach(function (one) {
          var notices = window.TargumNotices;
          if (!notices || !notices.note) return;
          var line = one.name + ": " + (one.instalment.hebrew || one.instalment.title);
          if (notices.bdi) {
            // Each name in the bell's own isolate (2026-10-06).
            line = document.createDocumentFragment();
            line.appendChild(notices.bdi(one.name));
            line.appendChild(document.createTextNode(": "));
            line.appendChild(notices.bdi(one.instalment.hebrew || one.instalment.title));
          }
          notices.note("series:" + one.id + ":" + one.instalment.id, line, {
            href: keyed(one.page || follow.readerOf(one)),
            label: t("home.open", "Open"),
          });
        });
      }
      return true;
    });
  }

  /* --- where a press landed the reader ----------------------------------------------- */

  /* The first finish in a language comes home (design.md §12, "The first finish goes
     home", 2026-10-12): the text is at the head of Continue, and this line says what the
     press did — "Finished <title> · +12 known · 96% of this part · 3 looked up · Undo" — with the one
     Undo that takes back the finish and the words. Read once, so a reload says nothing.
     It stays while the visit does: it is how a new reader learns where they are. */
  (function landHere() {
    var line = document.getElementById("arrived");
    var said = document.getElementById("arrived-said");
    var undo = document.getElementById("arrived-undo");
    var landed = window.TargumLanded && line && said ? window.TargumLanded.take() : null;
    if (!landed) return;
    window.TargumLanded.say(said, landed);
    line.hidden = false;
    if (!undo) return;
    undo.addEventListener("click", function () {
      if (!landed) return;
      window.TargumLanded.undo(landed);
      landed = null;
      said.textContent = t("reader.arrived.took-back", "Taken back.");
      undo.hidden = true;
    });
  })();

  // The upload card's address carries the key on a machine somebody runs themselves.
  Array.prototype.forEach.call(document.querySelectorAll("[data-home-link]"), function (link) {
    link.href = keyed(link.getAttribute("href"));
  });

  window.TargumHome = {
    draw: draw,
    mayArrive: mayArrive,
    // For the tests: what Continue would hold, without the page.
    gather: gatherContinue,
    // And one getting-ready card, as Continue draws it (targum-internal#694).
    buildCard: buildCard,
    next: nextUnfinished,
    places: mergePlaces,
    // The account's places as asked when the page opened, for `yours.js`'s shelf.
    asked: function () {
      return placed;
    },
    welcomeBack: welcomeBack,
    // Where a reader stands on one of Your path's paths (targum-internal#777).
    pathNext: pathNext,
    language: function () {
      return lang && lang.current ? lang.current(lang.learning ? lang.learning() : ["he"]) : "he";
    },
  };
})();
