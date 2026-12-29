/* Adding a text targum does not have, in any medium. One box takes a file, several
   files, a link, some of the language being added or a description; a line under it says what targum thinks it
   was given; every choice sits behind Change. Prices before anything is spent, and only
   spends once you have seen the number (design.md §12, 2026-09-13, targum-internal#249). */

(function () {
  "use strict";

  // The page's words in the reader's language, from `strings.js` (targum-internal#184).
  var t = window.TargumStrings.t;
  var tn = window.TargumStrings.tn;
  var CHANGE_LANGUAGE = t("add.change-language.beside", "Choose the language it's in beside Upload.");
  var WE_TRANSLATE = t("add.summary.we-translate", "we translate");
  function BROKEN_SAID() {
    return t("add.link.broken", "That isn't a whole link. Copy it again from the address bar.");
  }

  // `/account/me`, asked once for the whole page and shared: `keep.js` (targum-internal#484).
  function meOnce(address, options) {
    return window.targumMe ? window.targumMe(address, options) : fetch(address, options);
  }

  var key = window.TARGUM_KEY;
  /* Hosted there is no start-up key: the session cookie identifies the reader, and a key
     riding in every URL is a bearer token in browser history, on a shared screen, and in
     a Referer. Local it stays, because there it proves the page came from the terminal
     that started the process. Both cases are this one branch. */
  function keyed(path) {
    if (!key) return path;
    return path + (path.indexOf("?") < 0 ? "?" : "&") + "k=" + encodeURIComponent(key);
  }

  function keyHeaders(extra) {
    var head = extra || {};
    if (key) head["X-Targum-Key"] = key;
    return head;
  }
  var languageNames = window.TARGUM_LANGUAGES || {};
  // At the top, not inside the picker that first needed it: two other things on this page
  // ask it which language you read into, and a `var` in an IIFE is not a binding they can
  // see. Reaching for it from out here threw on load, and a throw here is the whole page —
  // `go.onclick` is assigned below it, so the Add button was never wired to anything.
  var lang = window.TargumLang;

  function named(code) {
    return languageNames[code] || (code || "").toUpperCase();
  }
  var drop = document.getElementById("drop");
  var fileInput = document.getElementById("file");
  //: The one box: a link, a text, or what the reader wants to read.
  var given = document.getElementById("given");
  var understood = document.getElementById("understood");
  var givenFiles = document.getElementById("given-files");
  //: The box's field and its well, put away while a file is held (the board's card,
  //: 2026-10-09): the well is what a refusal outlines.
  var givenField = document.getElementById("given-field");
  var givenWell = document.getElementById("given-well");
  var dropSay = document.getElementById("drop-say");
  var bringBox = document.getElementById("bring-box");
  var summary = document.getElementById("summary");
  var summaryLine = document.getElementById("summary-line");
  var change = document.getElementById("change");
  var choices = document.getElementById("options");
  var go = document.getElementById("go");
  var status = document.getElementById("status");
  var chosen = null;
  //: The translation the reader brought, if they brought one.
  var theirs = null;
  //: The last link that could not be fetched. A reel Instagram refused, downloaded and
  //: dropped in next, is still that reel: the link goes up with the file, and the server
  //: keeps it only if it is a video host's own address (targum-internal#255).
  var cameFrom = "";
  //: The quote for a post the reader brought, while it is the one on the page: reading
  //: its pictures sends it again by this id rather than the box (targum-internal#158).
  var posted = "";
  //: A post's own address on the three platforms a post is brought from.
  var POST_LINK = /^https?:\/\/([\w-]+\.)*(x|twitter|instagram|tiktok)\.com\//i;
  //: The post form's one door from outside it, filled in where the form is built below.
  var postForm = { open: function () {} };

  //: How long the box has to be still before the library is asked (targum-internal#251).
  //: A pause rather than a keystroke: the answer is worth nothing until a word is
  //: finished, and a request a character is a request a character wasted.
  var ALREADY_WAIT = 350;

  function ask(path, body) {
    return fetch(keyed(path), {
      method: body ? "POST" : "GET",
      headers: keyHeaders({ "Content-Type": "application/json" }),
      body: body ? JSON.stringify(body) : undefined,
    }).then(function (response) {
      return response.json();
    });
  }

  // One filled press per view (design.md §13): once the card holds the primary — a
  // priced card's Confirm, "in the Library"'s Open, done's Open it — the box's own
  // Upload steps back to tonal, and comes forward again when the card goes (#715).
  function oneFilled() {
    var offered = !status.hidden && !!(status.querySelector(".confirm") || status.querySelector(".btn.filled"));
    [go, document.getElementById("post-go")].forEach(function (press) {
      if (!press) return;
      press.classList.toggle("filled", !offered);
      press.classList.toggle("tonal", offered);
    });
  }

  function say(html, bad) {
    // Under the box, where the two columns are one (a phone): the card is brought into
    // view the first time it is drawn, so a press is never answered off the screen.
    //
    // Every time it is drawn, not only the first: the waiting line appeared first and the
    // price replaced it in place, so the price itself was never brought up (QA
    // 2026-10-20). "nearest" leaves a card that is already in view where it is. Where the
    // card has a press, it is the press that is brought into view, clear of the places
    // and Talk at the foot (`scroll-margin` in add.css).
    status.hidden = false;
    if (window.matchMedia && window.matchMedia("(max-width: 60rem)").matches && status.scrollIntoView) {
      var still = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
      setTimeout(function () {
        var confirm = status.querySelector(".confirm");
        var press = (confirm && confirm.parentNode) || status.querySelector(".row, .fault-panel") || status;
        if (press.scrollIntoView) press.scrollIntoView({ block: "nearest", behavior: still ? "auto" : "smooth" });
      }, 0);
    }
    if (bad) answered();
    status.className = "card status" + (bad ? " bad" : "");
    status.innerHTML = "";
    status.appendChild(html);
    oneFilled();
    // A refusal's first line wears the clay mark and stays ink (design.md §12,
    // 2026-10-09): it was a clay sentence.
    var first = bad && status.querySelector("p");
    if (first) first.classList.add("fault-marked");
  }

  /* What the box was given can't be used: said under the box, the box outlined, focus
     left in it (design.md §12, 2026-10-09). The card under the box steps aside, since
     the refusal is about what is in the box and not about anything priced. */
  function refuseBox(text) {
    answered();
    if (!window.TargumFault) return say(line(text), true);
    status.hidden = true;
    oneFilled();
    // With a file held the box's field is put away, and a line under it was never seen:
    // a refused photo looked like a press that did nothing (David, 2026-12-16). Then the
    // drop, which holds the file, is what is outlined, and choosing again takes it away.
    if (givenField && givenField.hidden) {
      window.TargumFault.field(fileInput, text, drop);
      return;
    }
    window.TargumFault.field(given, text, givenWell || drop);
  }
  //: The name the press's own refusals go by.
  var refused = refuseBox;

  /* The line under the box ("Thanks for the link. We'll work out how long it'll take.")
     is a promise, and a refusal is the answer to it: it stood over "We couldn't open that
     page" saying it was still being worked out (QA 2026-10-20). Put away until the box
     holds something else, as a price puts it away. */
  function answered() {
    quoted = holding();
    if (understood) understood.hidden = true;
  }

  /* targum out of reach: the connection's banner, whose Try again presses again. */
  function unreachable(again) {
    // The line under the box promised an answer, and this is one (#715).
    answered();
    status.hidden = true;
    oneFilled();
    if (window.TargumFault) window.TargumFault.unreachable(again);
  }

  /* A run of text set in its own language (design.md §14.3): Hebrew letters as the
     row's own language where that is written in them, Cyrillic as Russian, and Latin
     letters as the row's language only where that is written in them. `dir` is the
     run's own, from its letters. */
  function langRun(node, text, code) {
    node.setAttribute("dir", "auto");
    var said = String(text || "");
    var base = String(code || "").split("-")[0];
    if (/[\u0590-\u05FF]/.test(said)) node.setAttribute("lang", ["he", "yi", "arc"].indexOf(base) >= 0 ? base : "he");
    else if (/[\u0400-\u04FF]/.test(said)) node.setAttribute("lang", "ru");
    else if (base && ["he", "yi", "arc", "ru"].indexOf(base) < 0) node.setAttribute("lang", base);
    return node;
  }

  function line(text) {
    var p = document.createElement("p");
    p.style.margin = "0";
    p.textContent = text;
    return p;
  }

  /* --- the box -------------------------------------------------------------
   *
   * It never asks what kind of thing it was given. A file is known by its name, words
   * by their script and their length, and files that belong together are paired: a
   * recording with a subtitle file is a recording with its own transcript, and a text
   * with another in a Latin script is a text with its translation. Where a pairing
   * cannot tell, the first file is kept and the line says what to do with the other.
   *
   * The language is not guessed. Hebrew, Yiddish and Aramaic share a script, and a
   * reader cannot check a guess on a build they are about to pay for; the summary line
   * names the language last chosen, where it can be seen, and Change is where it is
   * changed. What the box does know is which letters that language is written in, and
   * those are the letters it looks for: with Italian chosen a paste of Italian is a text,
   * and nothing on the page says Hebrew (2026-09-14).
   */

  var RESTING = "";
  var SUBTITLES = /\.(srt|vtt)$/i;
  var TEXTUAL = /\.(txt|md|markdown)$/i;
  var MOVING = /\.(mp4|m4v|mov|webm|mkv)$/i;
  var LINK = /^https?:\/\/\S+$/i;
  //: A web address without its scheme: a host of letters, digits and hyphens with a
  //: top-level name of letters, and a path if it has one. One word, no spaces.
  var BARE = /^(?:www\.)?(?:[a-z0-9-]+\.)+[a-z]{2,}(?::\d+)?(?:[/?#]\S*)?$/i;
  //: One word that is meant as an address and is not a whole one.
  var BROKEN = /^(?:h?t?t?p?s?:?\/\/|www\.|ht+ps?\b|https?:)\S*$/i;
  //: A source targum reads directly, by its id (`ingest/fetch/__init__.py` FETCHERS).
  var IDENTIFIER = /^(gutenberg|sefaria|siddur|wikisource|dialogue|weekly|video):\S+$/i;
  //: Under this many words, a text is as likely a request as a text to read.
  var FEW = 12;
  //: Over this many words, words that are not the language being added are a text in
  //: some other language, not a request.
  var DESCRIBED = 40;

  //: Which letters each language that may be added is written in, and what they are
  //: called. A fact about writing rather than a setting; a language missing here is read
  //: as Hebrew letters, which is what the page did for all of them before 2026-09-14.
  var HEBREW = { letters: /[\u0590-\u05FF\uFB1D-\uFB4F]/g, called: t("add.script.hebrew", "Hebrew letters"), rtl: true };
  var LATIN = { letters: /\p{Script=Latin}/gu, called: t("add.script.latin", "the Latin alphabet"), rtl: false };
  var SCRIPTS = {
    he: HEBREW,
    yi: HEBREW,
    arc: HEBREW,
    ru: { letters: /\p{Script=Cyrillic}/gu, called: t("add.script.cyrillic", "Cyrillic letters"), rtl: false },
    fr: LATIN,
    it: LATIN,
  };

  //: English words that are not also words of French or Italian. A request is written in
  //: English and so is a translation, and with a language in the Latin alphabet chosen
  //: the letters alone cannot tell either of them from a text.
  var ENGLISH = /^(the|and|of|to|is|are|was|were|be|been|with|about|what|which|who|why|how|where|when|that|this|these|those|my|you|your|it|for|from|some|something|want|would|could|like|please|find|read|much|any|can|not|does|have|has|by|at|there|they|we|our|their|its|an|into|than|then)$/;

  // The language being added: the one the menu at the top shows.
  function adding() {
    var from = document.getElementById("from");
    return (from && from.value) || "he";
  }

  function scriptOf(code) {
    return SCRIPTS[code] || HEBREW;
  }

  // The share of the letters that are in the script of the language being added.
  function share(text, code) {
    var letters = String(text).match(/\p{L}/gu) || [];
    if (!letters.length) return 0;
    var ours = String(text).match(scriptOf(code).letters) || [];
    return ours.length / letters.length;
  }

  // Whether the words are English rather than the language being added. Only asked where
  // the two share an alphabet; anywhere else the letters have already said.
  function english(text, code) {
    if (scriptOf(code) !== LATIN) return false;
    var words = String(text).toLowerCase().match(/[a-z']+/g) || [];
    if (!words.length) return false;
    var hits = words.filter(function (word) {
      return ENGLISH.test(word);
    }).length;
    return hits / words.length >= 0.2;
  }

  // Whether some words are a text in the language being added.
  function inLanguage(text, code) {
    return share(text, code) >= 0.5 && !english(text, code);
  }

  // What the words in the box are.
  function readGiven() {
    var text = given ? given.value.trim() : "";
    if (!text) return { kind: "empty", text: "" };
    if (LINK.test(text) || IDENTIFIER.test(text)) return { kind: "link", text: text };
    // An address copied without its https:// — "www.ynet.co.il/news/…" — is still a link.
    // It was read as a description, and Upload then spent a turn of the conversation
    // looking for what it already was (QA 2026-10-20).
    if (BARE.test(text)) return { kind: "link", text: "https://" + text };
    // One word that is plainly meant as an address and is not one ("htps//ynet…"): said
    // under the box, rather than looked for as if it were a request.
    if (BROKEN.test(text)) return { kind: "broken", text: text };
    // A link with a few words after it — "https://… the article about the election" —
    // is still the link (2026-09-14). It was read as a description, and Continue then
    // said the same sentence again, as an error.
    var leading = /^(https?:\/\/\S+)\s+(?!https?:)[\s\S]*$/i.exec(text);
    if (leading) return { kind: "link", text: leading[1] };
    var words = text.split(/\s+/).length;
    if (inLanguage(text, adding())) {
      var sentence = /[.!?׃:]\s*$|[.!?׃]\s/.test(text);
      return { kind: words <= FEW && !sentence ? "few" : "text", text: text, words: words };
    }
    if (words <= DESCRIBED) return { kind: "description", text: text, words: words };
    return { kind: "foreign", text: text, words: words };
  }

  function medium(file) {
    // A voice note is a recording whatever its container: Chrome records into webm,
    // which is also a film's, and the line said "Thanks for the video." (QA 2026-10-20).
    if (file && file.recordedSeconds) return "recording";
    if (isAudio(file)) return MOVING.test(file.name) ? "video" : "recording";
    if (SUBTITLES.test(file.name)) return "subtitles";
    if (bringing.isPicture(file)) return "picture";
    if (bringing.isPdf(file)) return "pdf";
    if (/\.epub$/i.test(file.name)) return "book";
    if (TEXTUAL.test(file.name)) return "text";
    return "other";
  }

  // The first few kilobytes of a text file, which is enough to know its script.
  function head(file) {
    return new Promise(function (resolve) {
      var reader = new FileReader();
      reader.onload = function () {
        resolve(String(reader.result || ""));
      };
      reader.onerror = function () {
        resolve("");
      };
      reader.readAsText(file.slice(0, 4096));
    });
  }

  //: What the last pairing had to say, when it could not pair.
  var unpaired = "";
  //: What the box paired by itself, so that new files put down only that, and never a
  //: translation or a transcript the reader brought under Change.
  var paired = { translation: false, transcript: false };

  function putDownPaired() {
    if (paired.translation) translationHalf.putDown();
    if (paired.transcript) transcriptHalf.putDown();
    paired = { translation: false, transcript: false };
  }

  function hold(files) {
    chosen = files && files.length ? files : null;
    if (window.TargumAddAudio) {
      window.TargumAddAudio.toggle(!!chosen && chosen.length === 1 && isAudio(chosen[0]));
    }
    var row = document.getElementById("translation-row");
    // A recording, a PDF or pictures go up in pieces, and a translation is not sent
    // with them: the row that offers one is not there.
    if (row) row.hidden = !!chosen && inPieces(chosen);
  }

  // Files from the box, the picker or the clipboard: whatever was held is put down,
  // along with anything paired to it, and the new files are paired afresh.
  function take(files) {
    // Nothing new can be made here now: a file is not taken to be turned away (#715).
    if (SHUT) return Promise.resolve();
    var list = bringing.listed(files);
    if (!list.length) return Promise.resolve();
    if (given) given.value = "";
    unpaired = "";
    putDownPaired();
    var kinds = list.map(medium);
    function count(kind) {
      return kinds.filter(function (one) {
        return one === kind;
      }).length;
    }
    function first(kind) {
      return list[kinds.indexOf(kind)];
    }

    if (list.length === 2 && count("recording") + count("video") === 1 && count("subtitles") === 1) {
      hold([first("recording") || first("video")]);
      transcriptHalf.take(first("subtitles"));
      paired.transcript = true;
      settle();
      return Promise.resolve();
    }
    if (list.length === 2 && count("text") === 2) {
      return Promise.all(list.map(head)).then(function (heads) {
        var code = adding();
        var ours = heads.map(function (text) {
          return inLanguage(text, code);
        });
        var text = ours[0] ? 0 : ours[1] ? 1 : -1;
        if (text < 0 || ours[1 - text]) {
          hold([list[0]]);
          unpaired =
            text < 0
              ? t(
                  "add.unpaired.neither",
                  "Neither reads as {language}, so we'll use only {file}. You can add a translation under Change.",
                  { language: named(code), file: list[0].name }
                )
              : t(
                  "add.unpaired.both",
                  "Both read as {language}, so we'll use only {file}. You can add a translation under Change.",
                  { language: named(code), file: list[0].name }
                );
        } else {
          hold([list[text]]);
          translationHalf.take(list[1 - text]);
          paired.translation = true;
        }
        settle();
      });
    }
    if (list.length > 1 && count("picture") === list.length) {
      hold(list);
    } else if (list.length > 1) {
      hold([list[0]]);
      unpaired = t(
        "add.unpaired.many",
        "We'll use only {file}. Files go together as a recording and its subtitles, or a text and its translation.",
        { file: list[0].name }
      );
    } else {
      hold(list);
    }
    settle();
    return Promise.resolve();
  }

  function forget() {
    unpaired = "";
    hold(null);
    putDownPaired();
    fileInput.value = "";
    settle();
  }

  function sized(files) {
    var total = 0;
    files.forEach(function (file) {
      total += file.size || 0;
    });
    return total >= 1048576
      ? t("add.size.mb", "{n} MB", { n: (total / 1048576).toFixed(1) })
      : t("add.size.kb", "{n} KB", { n: Math.max(1, Math.round(total / 1024)) });
  }

  // One chip per file in the box, and one for whatever was paired to it.
  function drawFiles() {
    if (!givenFiles) return;
    givenFiles.textContent = "";
    var rows = [];
    if (chosen) {
      rows.push({
        // A voice note says what it is and how long it runs; a blob's name says neither
        // (targum-internal#254). Its length is timed from the press, which is exact and
        // needs nothing decoded.
        label:
          chosen.length === 1 && chosen[0].recordedSeconds
            ? t("add.recorded", "Recorded just now · {length}", {
                length: clock(chosen[0].recordedSeconds),
              })
            : chosen.length === 1
              ? chosen[0].name
              : tn("add.photos", chosen.length, "{n} photo of pages", "{n} photos of pages"),
        size: sized(chosen),
        remove: forget,
      });
    }
    var transcript = transcriptHalf.held();
    if (transcript) rows.push({ label: transcript.name, role: t("add.role.transcript", "transcript"), size: sized([transcript]), remove: transcriptHalf.putDown });
    if (theirs) rows.push({ label: theirs.name, role: t("add.role.translation", "translation"), size: sized([theirs]), remove: translationHalf.putDown });
    rows.forEach(function (row) {
      var li = document.createElement("li");
      li.className = "given-file";
      var name = document.createElement("span");
      name.className = "given-file-name";
      name.textContent = row.label;
      li.appendChild(name);
      var meta = document.createElement("span");
      meta.className = "given-file-meta";
      meta.textContent = (row.role ? row.role + " · " : "") + row.size;
      li.appendChild(meta);
      var x = document.createElement("button");
      x.type = "button";
      x.className = "given-file-x";
      x.setAttribute("aria-label", t("add.remove", "Remove {file}", { file: row.label }));
      x.textContent = "×";
      x.onclick = function () {
        row.remove();
        settle();
      };
      li.appendChild(x);
      givenFiles.appendChild(li);
    });
    givenFiles.hidden = !rows.length;
    // A refusal of the file held goes with it, whichever way the file goes.
    if (window.TargumFault) window.TargumFault.clear(fileInput);
    if (given) given.hidden = !!chosen;
    if (givenField) givenField.hidden = !!chosen;
    if (dropSay) dropSay.hidden = !!chosen;
  }

  // Nothing new can be made on this box (the server draws Upload disabled and says so in
  // a banner): the line under the field said "Press Upload and we'll look for it" and
  // "We'll work out how long it'll take" over a button that would not press (QA
  // 2026-10-11), so it says what the banner says instead.
  var SHUT = !!(go && go.disabled);

  // With no connection the line under the box says why Upload is greyed (design.md §12,
  // "With no connection, a page says what still works"): `offline.js` greys the press,
  // and the reason stood only in a tooltip nobody on a phone could see (QA 2026-10-20).
  function away() {
    if (typeof navigator !== "undefined" && navigator.onLine === false) return true;
    var root = document.documentElement;
    return !!(root && root.classList && root.classList.contains("is-away"));
  }
  if (window.addEventListener) {
    window.addEventListener("offline", function () {
      setTimeout(settle, 0);
    });
    window.addEventListener("online", function () {
      setTimeout(settle, 0);
    });
  }

  // What targum thinks it was given, in a sentence.
  function understanding() {
    if (away()) return t("offline.upload-needs", "Uploading needs a connection.");
    if (SHUT) {
      // The notice above the box already says that nothing new can be made; said here
      // too, the page told it twice (QA 2026-10-20). The line keeps what still works.
      return t("add.no-key.fact", "Everything you have still opens.");
    }
    if (chosen) {
      var kind = medium(chosen[0]);
      var transcript = transcriptHalf.held();
      var said = {
        recording: t("add.thanks.recording", "Thanks for the recording."),
        video: t("add.thanks.video", "Thanks for the video."),
        subtitles: t("add.thanks.subtitles", "Thanks for the subtitles. We'll read them as a text."),
        picture:
          chosen.length > 1
            ? t("add.thanks.photos", "Thanks for the photos. We'll read all {n} pages as one text.", { n: chosen.length })
            : t("add.thanks.photo", "Thanks for the photo. We'll read the page as it's printed."),
        pdf: t("add.thanks.pdf", "Thanks for the PDF."),
        book: t("add.thanks.book", "Thanks for the book."),
        text: t("add.thanks.text", "Thanks for the text."),
        other: t("add.thanks.other", "Thanks for the file."),
      }[kind];
      if (kind === "recording" || kind === "video") {
        said +=
          " " +
          (transcript
            ? t("add.spoken.theirs", "We'll use the transcript that came with it, so there's nothing to write down.")
            : t("add.spoken.ours", "We'll write down what's said, part by part."));
      }
      if (theirs) said += " " + t("add.translation.theirs", "We'll line up your translation with it, sentence by sentence.");
      return unpaired ? said + " " + unpaired : said;
    }
    var read = readGiven();
    if (read.kind === "link") return t("add.thanks.link", "Thanks for the link. We'll work out how long it'll take.");
    if (read.kind === "broken") return BROKEN_SAID();
    if (read.kind === "text") {
      return tn("add.words", read.words, "That's {n} word of {language}.", "That's {n} words of {language}.", {
        language: named(adding()),
      });
    }
    if (read.kind === "few") {
      return t("add.few", "A few words. We'll read them as a text.");
    }
    if (read.kind === "description") {
      // Said *before* the press, because the press is what spends: looking is a turn of
      // conversation and is metered like one (targum-internal#253). The old line sent
      // them to the drawer; Continue does it in place now.
      return t(
        "add.description.look.upload",
        "That sounds like what you want to read. Press Upload and we'll look for it."
      );
    }
    if (read.kind === "foreign") {
      var code = adding();
      return english(read.text, code)
        ? t("add.foreign.english", "You're adding {language}, and this reads as English.", { language: named(code) }) +
            " " +
            CHANGE_LANGUAGE
        : t("add.foreign.script", "You're adding {language}, and this isn't in {script}.", {
            language: named(code),
            script: scriptOf(code).called,
          }) +
            " " +
            CHANGE_LANGUAGE;
    }
    return RESTING;
  }

  // What Translation says under its two choices.
  function lineUp(mine) {
    return mine
      ? t("add.how.mine", "We'll line it up with the {language}, sentence by sentence.", { language: named(adding()) })
      : t("add.how.ours", "We'll translate it, sentence by sentence.");
  }

  // Every choice on one line, and Change at the end of it.
  function summarise() {
    var from = document.getElementById("from");
    var to = document.getElementById("to");
    var parts = [named(from && from.value) + " → " + named(to && to.value)];
    var typed = document.getElementById("pasted-translation");
    if (!(chosen && inPieces(chosen))) {
      parts.push(theirs || (typed && typed.value.trim()) ? t("add.summary.your-translation", "your translation") : WE_TRANSLATE);
    } else {
      parts.push(WE_TRANSLATE);
    }
    if (chosen && chosen.length === 1 && isAudio(chosen[0])) {
      parts.push(
        transcriptHalf.held() ? t("add.summary.your-transcript", "your transcript") : t("add.summary.we-transcribe", "we transcribe")
      );
    }
    return parts.join(" · ");
  }

  //: What the box held when its card arrived. The line under the box ("We'll work out
  //: how long it'll take") is a promise the card keeps, so it is put away while the
  //: card is up and comes back the moment the box holds something else (2026-10-01).
  var quoted = null;

  function holding() {
    return chosen
      ? chosen
          .map(function (file) {
            return file.name;
          })
          .join("\n")
      : readGiven().text;
  }

  // Everything the box says, drawn again from what it holds.
  function settle() {
    drawFiles();
    var name = named(adding());
    if (given) {
      // The board's examples, and the one thing a link field takes that a reader would
      // not guess: the text itself, in the language chosen (2026-10-09).
      // The board's examples, the text itself in the language chosen, and what a reader
      // wants in their own words, which Upload looks for in place (David, 2026-10-10).
      given.placeholder = t("add.given.placeholder.say", "An article, a video, a podcast, some {language}, or say what you want", {
        language: name,
      });
      given.setAttribute(
        "aria-label",
        t("add.given.label.say", "A link, some {language}, or what you're looking for", { language: name })
      );
    }
    var note = document.getElementById("how-note");
    var mine = document.querySelector('[data-how="mine"]');
    if (note && mine) note.textContent = lineUp(mine.getAttribute("aria-pressed") === "true");
    var read = readGiven();
    if (understood) {
      understood.textContent = understanding();
      understood.hidden = !understood.textContent || (quoted !== null && quoted === holding());
    }
    var something = !!chosen || read.kind === "link" || read.kind === "text" || read.kind === "few";
    if (summary) {
      summary.hidden = !something && (!choices || choices.hidden);
      summaryLine.textContent = summarise();
    }
  }

  // Change: the manual page, open for whoever opened it last in this browser.
  var OPENED = "targum:add-choices";
  function openChoices(on) {
    if (!choices || !change) return;
    choices.hidden = !on;
    change.setAttribute("aria-expanded", on ? "true" : "false");
    change.textContent = on ? t("add.done", "Done") : t("add.change", "Change");
    try {
      if (on) localStorage.setItem(OPENED, "open");
      else localStorage.removeItem(OPENED);
    } catch (e) {
      /* nowhere to keep it; the choices still open */
    }
    settle();
  }
  if (change) {
    change.onclick = function () {
      openChoices(choices.hidden);
    };
  }
  if (choices) {
    // A choice made there is said on the line at once.
    choices.addEventListener("click", function () {
      setTimeout(settle, 0);
    });
    choices.addEventListener("change", settle);
    choices.addEventListener("input", settle);
  }

  document.getElementById("choose").onclick = function () {
    fileInput.click();
  };

  fileInput.onchange = function () {
    if (fileInput.files[0]) take(Array.prototype.slice.call(fileInput.files));
  };

  /* Something the reader recorded themselves (targum-internal#254; restored 2026-10-10).
     The recording is `speak.js`'s, the same one the composer's Speak uses; what a clip is
     for is the caller's business, and here it is a file like any dropped one — up the
     chunked door, priced as a recording on the card, and spent only by Confirm. Nothing
     new on the server at all.

     The button is drawn only where the browser can record, so the page never offers
     what it cannot do. */
  var recordButton = document.getElementById("record");
  var recordWord = document.getElementById("record-word");
  var speaking = window.TargumSpeak;
  if (recordButton && speaking && speaking.can && !SHUT) {
    recordButton.hidden = false;
    var startedAt = 0;
    recordButton.onclick = function () {
      if (speaking.recording()) {
        // The word follows the press, the way the composer's does: Stop while it runs.
        speaking.toggle(recordButton);
        return;
      }
      startedAt = Date.now();
      var going = speaking.toggle(
        recordButton,
        function (clip) {
          if (recordWord) recordWord.textContent = t("add.record", "Record");
          var seconds = Math.max(1, Math.round((Date.now() - startedAt) / 1000));
          // Named for what it is, because a blob has no name of its own and a reader
          // looking at their uploads should see a voice note and not "blob".
          var name = "voice-note." + (extensionOf(clip.type) || "webm");
          var note = new File([clip], name, { type: clip.type || "audio/webm" });
          note.recordedSeconds = seconds;
          take([note]);
        },
        function (why) {
          if (recordWord) recordWord.textContent = t("add.record", "Record");
          say(line(why), true);
        },
        t("add.record", "Record")
      );
      if (going && recordWord) recordWord.textContent = t("speak.stop", "Stop");
    };
  }

  // What a browser called the clip it just made, as a file's last piece: "audio/webm;
  // codecs=opus" is a webm. Empty where the type says nothing, and the caller falls back.
  function extensionOf(type) {
    var kind = String(type || "").split(";")[0].trim().toLowerCase();
    return (
      {
        "audio/webm": "webm",
        "audio/ogg": "ogg",
        "audio/opus": "opus",
        "audio/mp4": "m4a",
        "audio/mpeg": "mp3",
        "audio/wav": "wav",
      }[kind] || ""
    );
  }

  // The whole card is where a file is dropped; the dashed place says so.
  var dropOn = bringBox || drop;
  ["dragenter", "dragover"].forEach(function (name) {
    dropOn.addEventListener(name, function (event) {
      event.preventDefault();
      drop.classList.add("over");
    });
  });
  ["dragleave", "drop"].forEach(function (name) {
    dropOn.addEventListener(name, function (event) {
      event.preventDefault();
      drop.classList.remove("over");
    });
  });
  // The dashed place is itself a press for choosing (board UploadPhone: the place is
  // the button on a phone); a press on anything inside it that is its own button is not.
  // Off with Upload where nothing new can be made (#715).
  if (dropSay && SHUT) dropSay.setAttribute("aria-disabled", "true");
  if (dropSay) {
    dropSay.addEventListener("click", function () {
      if (!SHUT) fileInput.click();
    });
    dropSay.addEventListener("keydown", function (event) {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        if (!SHUT) fileInput.click();
      }
    });
  }
  dropOn.addEventListener("drop", function (event) {
    var files = event.dataTransfer && event.dataTransfer.files;
    if (files && files[0]) take(Array.prototype.slice.call(files));
  });

  /* Whether the library already has what is being typed (targum-internal#251).

     `instead()` says this too, but only after Continue and only once `/prepare` has
     answered — which means a reader is told a text is already here *after* being quoted
     a price for making a second copy of it. This asks while they type.

     Asked of the catalogue and nothing else: no fetch of the source, no model, no job.
     One request in flight at a time and none until the typing pauses, because the box
     is typed into a character at a time and the answer is worth nothing until it is
     finished. An answer that arrives for text that is no longer in the box is dropped. */
  var alreadyBox = document.getElementById("already");
  var askingAlready = 0;
  var alreadyFor = "";

  function showAlready(entry) {
    if (!alreadyBox) return;
    alreadyBox.textContent = "";
    if (!entry || !entry.id) {
      alreadyBox.hidden = true;
      return;
    }
    var head = document.createElement("p");
    head.className = "already-line";
    var sentence = entry.translations
      ? t("add.already.translated", "{title} is already in the library, with a translation a person published.")
      : t("add.already", "{title} is already in the library.");
    var at = sentence.indexOf("{title}");
    if (at < 0) at = 0;
    head.appendChild(document.createTextNode(sentence.slice(0, at)));
    var bold = document.createElement("b");
    bold.textContent = entry.title;
    langRun(bold, entry.title, entry.language);
    head.appendChild(bold);
    head.appendChild(document.createTextNode(sentence.slice(at).replace("{title}", "")));
    alreadyBox.appendChild(head);

    var row = document.createElement("div");
    row.className = "row";
    var open = document.createElement("button");
    open.type = "button";
    open.className = "btn filled";
    open.textContent = t("add.already.open", "Open {title}", { title: entry.title });
    open.onclick = function () {
      // A verse of the Torah opens the portion that reads it (targum-internal#446).
      window.location.href = keyed(entry.opens || "/library/" + entry.id);
    };
    row.appendChild(open);
    // A reference is not a text anybody brings a copy of: Open is the whole answer.
    if (entry.opens) {
      alreadyBox.appendChild(row);
      alreadyBox.hidden = false;
      return;
    }
    // The way past it, named as what it is rather than as a refusal of the offer: some
    // readers want their own copy, and Continue would have done it anyway.
    var mine = document.createElement("button");
    mine.type = "button";
    mine.className = "btn ghost";
    mine.textContent = t("add.already.mine", "Bring my own copy");
    mine.onclick = function () {
      alreadyBox.hidden = true;
      if (go) go.click();
    };
    row.appendChild(mine);
    alreadyBox.appendChild(row);
    alreadyBox.hidden = false;
  }

  function askAlready() {
    if (!alreadyBox || !given) return;
    var typed = String(given.value || "").trim();
    if (typed === alreadyFor) return;
    alreadyFor = typed;
    if (typed.length < 2 || chosen) {
      showAlready(null);
      return;
    }
    var mine = ++askingAlready;
    ask("/already", { text: typed })
      .then(function (entry) {
        // The box has moved on: this answer is about something the reader has stopped
        // typing, and drawing it would be answering a question they withdrew.
        if (mine !== askingAlready || String(given.value || "").trim() !== typed) return;
        showAlready(entry);
      })
      .catch(function () {
        if (mine === askingAlready) showAlready(null);
      });
  }

  var alreadySoon = null;
  function askAlreadySoon() {
    if (alreadySoon) clearTimeout(alreadySoon);
    alreadySoon = setTimeout(askAlready, ALREADY_WAIT);
  }

  if (given) {
    given.addEventListener("input", settle);
    given.addEventListener("input", askAlreadySoon);
    // Typing is starting over; a file dropped after that is not the refused link's.
    given.addEventListener("input", function () {
      cameFrom = "";
    });
    // A screenshot on the clipboard is a file like any other.
    given.addEventListener("paste", function (event) {
      var files = event.clipboardData && event.clipboardData.files;
      if (files && files.length) {
        event.preventDefault();
        take(Array.prototype.slice.call(files));
      }
    });
    // A pasted text keeps its lines; ⌘ or Ctrl with Enter is Continue.
    given.addEventListener("keydown", function (event) {
      if (event.key === "Enter" && (event.metaKey || event.ctrlKey)) {
        event.preventDefault();
        go.click();
      }
    });
  }

  /* --- a description, looked for in place (targum-internal#253) ------------------- */

  /* One turn of conversation on Add itself, rather than handed to the drawer. The turn
     is a `job` row of kind `chat` like any other — it goes through `/chat/say`, which is
     the same door the composer uses, so the rails see it and the allowance is charged
     once.

     What comes back is **found**, not quoted: titles, links and what the feed's own hook
     said about each. Nothing has been fetched and nothing priced. Choose puts the link
     in the box and presses Continue, so the card and the price a chosen result gets are
     not a copy of the pasted-link path — they are that path. */

  // The page already has a `clock`, further down and better than the one I wrote:
  // it carries hours and pads its minutes. Two would have been one too many, and
  // the second would have been the one nobody saw — a function declaration hoists,
  // so the later of two in a scope is the one that runs.
  var looking = null;

  function foundCard(row) {
    var card = document.createElement("div");
    card.className = "found-result";
    var head = document.createElement("p");
    head.className = "found-title";
    head.textContent = row.title || row.link;
    if (row.title) langRun(head, row.title, row.language);
    card.appendChild(head);

    var facts = [];
    var medium = {
      podcast: t("add.found.recording", "a recording"),
      video: t("add.found.video", "a video"),
      news: t("add.found.article", "an article"),
    }[String(row.kind || "")];
    if (medium) facts.push(medium);
    if (row.publisher) facts.push(String(row.publisher));
    if (row.seconds) facts.push(clock(row.seconds));
    if (row.known_share !== null && row.known_share !== undefined) {
      // An exact percentage, never a count in ten (targum-internal#560), and never
      // rounded into a lie, as `level.known_percent` keeps it.
      var share = Number(row.known_share);
      var percent = Math.max(0, Math.min(100, Math.round(share * 100)));
      if (share < 1 && percent >= 100) percent = 99;
      if (share > 0 && percent <= 0) percent = 1;
      facts.push(
        row.known_estimated
          ? t("add.found.estimate", "You know about {n}% of the words (our estimate)", { n: percent })
          : t("add.found.share", "You know {n}% of the words", { n: percent })
      );
    }
    if (facts.length) {
      var said = document.createElement("p");
      said.className = "found-facts";
      said.textContent = facts.join(" \u00b7 ");
      card.appendChild(said);
    }

    var choose = document.createElement("button");
    choose.type = "button";
    choose.className = "btn ghost";
    choose.textContent = t("add.found.choose", "Choose");
    choose.onclick = function () {
      // The box, then Continue: the same path a pasted link takes, because it is that
      // path. Nothing about a chosen result is priced here.
      given.value = String(row.link || "");
      // The box changed by script, so the handlers that read it are told:  is
      // what an  event runs, and Continue reads what it leaves behind.
      settle();
      go.click();
    };
    card.appendChild(choose);
    return card;
  }

  function look(text) {
    if (looking) return;
    looking = text;
    say(line(t("add.looking", "We're looking\u2026")));
    ask("/chat/say", { text: text })
      .then(function (asked) {
        if (asked.error) throw new Error(asked.error);
        return wait(asked.chat, asked.turn);
      })
      .then(function (state) {
        looking = null;
        drawFound(state);
      })
      .catch(function (error) {
        looking = null;
        say(line(String((error && error.message) || t("add.could-not-send", "We couldn't send that. Try again."))), true);
      });
  }

  function wait(chat, n) {
    return new Promise(function (settle, fail) {
      var tries = 0;
      (function poll() {
        ask("/chat/turn/" + encodeURIComponent(chat) + "/" + n)
          .then(function (state) {
            if (state.error && state.done) return fail(new Error(state.error));
            if (state.done) {
              state.chat = chat;
              state.n = n;
              return settle(state);
            }
            if (++tries > 90) return fail(new Error(t("add.looking.slow", "We took too long looking for that. Try again.")));
            setTimeout(poll, 800);
          })
          .catch(fail);
      })();
    });
  }

  function drawFound(state) {
    var rows = state.found || [];
    var box = document.createDocumentFragment();
    if (!rows.length) {
      // The turn still cost what it cost, so it is still said. A search that found
      // nothing is an answer, and the model's own words are the best thing to show.
      box.appendChild(line(state.text ? plain(state.text) : t("add.looking.nothing", "We didn't find anything for that. Try different words, or paste a link.")));
    } else {
      box.appendChild(line(t("add.looking.found", "What we found")));
      rows.forEach(function (row) {
        box.appendChild(foundCard(row));
      });
    }
    // No cost line. It said what the turn took as a clock ("Looking used 0:07 of your
    // credits"), and chatting is included (design.md §12, 2026-09-24): a search is a
    // turn of it, so there is nothing to charge and nothing to say (copy audit,
    // 2026-09-28).
    say(box);
  }

  /* --- the translation, where the reader has one ----------------------------- */

  /* Same drop zone, same three states, one text down. Its own copy rather than a shared
     one: the two zones hold different files and say different things, and a version of
     this that took both had four arguments and told you less than this does. */
  var translationHalf = (function () {
    var half = document.getElementById("have-translation");
    var zone = document.getElementById("drop-translation");
    var field = document.getElementById("translation");
    var choose = document.getElementById("choose-translation");
    var undo = document.getElementById("unchoose-translation");
    var how = document.getElementById("how");
    var note = document.getElementById("how-note");
    if (!zone || !field || !how) return { take: function () {}, putDown: function () {} };

    var LABEL = zone.querySelector(".drop-label").textContent;
    var NOTE = zone.querySelector(".drop-note").textContent;

    function show() {
      var picked = theirs !== null;
      zone.querySelector(".drop-label").textContent = picked ? theirs.name : LABEL;
      zone.querySelector(".drop-note").textContent = picked
        ? t("add.size.kb", "{n} KB", { n: Math.round(theirs.size / 1024) })
        : NOTE;
      choose.hidden = picked;
      undo.hidden = !picked;
    }

    function take(file) {
      theirs = file;
      show();
    }

    choose.onclick = function () {
      field.click();
    };
    field.onchange = function () {
      if (field.files[0]) take(field.files[0]);
    };
    undo.onclick = function () {
      theirs = null;
      field.value = "";
      show();
    };
    ["dragenter", "dragover"].forEach(function (name) {
      zone.addEventListener(name, function (event) {
        event.preventDefault();
        zone.classList.add("over");
      });
    });
    ["dragleave", "drop"].forEach(function (name) {
      zone.addEventListener(name, function (event) {
        event.preventDefault();
        zone.classList.remove("over");
      });
    });
    zone.addEventListener("drop", function (event) {
      var file = event.dataTransfer && event.dataTransfer.files[0];
      if (file) take(file);
    });

    Array.prototype.forEach.call(how.querySelectorAll("[data-how]"), function (press) {
      press.addEventListener("click", function () {
        var mine = press.getAttribute("data-how") === "mine";
        Array.prototype.forEach.call(how.querySelectorAll("[data-how]"), function (other) {
          other.setAttribute(
            "aria-pressed",
            other === press ? "true" : "false"
          );
        });
        half.hidden = !mine;
        note.textContent = lineUp(mine);
        // Switching back to Make one puts down whatever was brought: leaving it attached
        // would send a translation the reader had just said they did not want to use.
        if (!mine) {
          var typed = document.getElementById("pasted-translation");
          if (typed) typed.value = "";
          if (theirs) {
            theirs = null;
            field.value = "";
            show();
          }
        }
      });
    });

    // For the box, which pairs a translation without anybody pressing I have one.
    return {
      take: function (file) {
        how.querySelector('[data-how="mine"]').click();
        take(file);
      },
      putDown: function () {
        if (theirs || !half.hidden) how.querySelector('[data-how="make"]').click();
      },
    };
  })();

  /* --- a recording, and the transcript it may have come with ----------------- */

  var AUDIO = /\.(mp3|m4a|m4b|aac|ogg|opus|flac|wav|mp4|m4v|mov|webm|mkv)$/i;

  function isAudio(file) {
    return !!(file && AUDIO.test(file.name));
  }
  // Anything that goes up the chunked door: a recording, a picture, a PDF.
  function inPieces(files) {
    return files.some(function (file) {
      return isAudio(file) || bringing.isPicture(file) || bringing.isPdf(file);
    });
  }

  //: The transcript the reader brought for their recording, if they brought one.
  var spokenText = null;

  var transcriptHalf = (function () {
    var step = document.getElementById("audio-extra");
    var zone = document.getElementById("drop-transcript");
    var field = document.getElementById("transcript");
    var choose = document.getElementById("choose-transcript");
    var undo = document.getElementById("unchoose-transcript");
    var how = document.getElementById("spoken-how");
    var note = document.getElementById("spoken-note");
    var half = document.getElementById("have-transcript");
    if (!step || !zone || !field || !how) {
      return { take: function () {}, putDown: function () {}, held: function () { return null; } };
    }

    var LABEL = zone.querySelector(".drop-label").textContent;
    var NOTE = zone.querySelector(".drop-note").textContent;

    function show() {
      var picked = spokenText !== null;
      zone.querySelector(".drop-label").textContent = picked ? spokenText.name : LABEL;
      zone.querySelector(".drop-note").textContent = picked
        ? t("add.size.kb", "{n} KB", { n: Math.round(spokenText.size / 1024) })
        : NOTE;
      choose.hidden = picked;
      undo.hidden = !picked;
    }

    choose.onclick = function () {
      field.click();
    };
    field.onchange = function () {
      if (field.files[0]) {
        spokenText = field.files[0];
        show();
      }
    };
    undo.onclick = function () {
      spokenText = null;
      field.value = "";
      show();
    };
    ["dragenter", "dragover"].forEach(function (name) {
      zone.addEventListener(name, function (event) {
        event.preventDefault();
        zone.classList.add("over");
      });
    });
    ["dragleave", "drop"].forEach(function (name) {
      zone.addEventListener(name, function (event) {
        event.preventDefault();
        zone.classList.remove("over");
      });
    });
    zone.addEventListener("drop", function (event) {
      var file = event.dataTransfer && event.dataTransfer.files[0];
      if (file) {
        spokenText = file;
        show();
      }
    });

    Array.prototype.forEach.call(how.querySelectorAll("[data-spoken]"), function (press) {
      press.addEventListener("click", function () {
        var mine = press.getAttribute("data-spoken") === "mine";
        Array.prototype.forEach.call(how.querySelectorAll("[data-spoken]"), function (other) {
          other.setAttribute("aria-pressed", other === press ? "true" : "false");
        });
        half.hidden = !mine;
        note.textContent = mine
          ? t("add.spoken.timings", "We'll keep its timings, so there's nothing to write down.")
          : t("add.spoken.parts", "We'll write down what's said, part by part.");
        if (!mine && spokenText) {
          spokenText = null;
          field.value = "";
          show();
        }
      });
    });

    // The step exists only while the chosen file is a recording.
    window.TargumAddAudio = {
      toggle: function (on) {
        step.hidden = !on;
        if (!on && spokenText) {
          spokenText = null;
          field.value = "";
          show();
        }
      },
    };

    // For the box, which pairs a subtitle file with its recording without anybody
    // pressing I have one.
    return {
      take: function (file) {
        how.querySelector('[data-spoken="mine"]').click();
        spokenText = file;
        show();
      },
      putDown: function () {
        if (spokenText || !half.hidden) how.querySelector('[data-spoken="make"]').click();
      },
      held: function () {
        return spokenText;
      },
    };
  })();

  // The upload, the price and the plain words for a build are bring.js's now: the same
  // three the box on Learn and the conversation page use, so no page answers the one
  // question differently.
  var bringing = window.TargumBring;
  function uploadInChunks(file, tell) {
    return bringing.uploadInChunks(file, tell);
  }

  /* --- building ------------------------------------------------------------ */

  // The language chosen here is the one the library and the words page open on.
  //
  // The note under it says how far along that language is, in the word the picker beside
  // it uses. `TargumLang.betaNote` is not enough here: it calls everything that is not
  // Hebrew beta, and it names a language from a list this page does not carry — Aramaic
  // came out of it as "ARC".
  (function () {
    var from = document.getElementById("from");
    var note = document.getElementById("from-beta");
    var stages = window.TARGUM_READING || [];
    var was = lang.current(
      stages.map(function (row) {
        return row.code;
      })
    );
    if (was) from.value = was;

    function say() {
      var code = from.value;
      var found = null;
      stages.forEach(function (row) {
        if (row.code === code) found = row;
      });
      // The stage is the badge's word (`stages.DECLARED`, design.md §12 2026-10-12): the
      // note is for a language that promises reading and translation and nothing more.
      note.hidden = !found || found.stage !== "experimental";
      if (!note.hidden) {
        note.textContent = t("lang.beta-note", "{language} is new here, and still experimental.", {
          language: found.name,
        });
      }
      if (code) lang.set(code);
    }
    from.addEventListener("change", say);
    say();

    // The nav's language menu is the same choice (2026-09-13). Picking there sets this
    // picker rather than opening the page again, so switching language never throws away
    // what is already in the box; picking here moves the menu with it.
    var names = window.TARGUM_LANGUAGES || {};
    function drawMenu() {
      var codes = [];
      for (var n = 0; n < from.options.length; n++) codes.push(from.options[n].value);
      lang.switcher(document.getElementById("langs"), codes, names, from.value, function (code) {
        if (codes.indexOf(code) < 0) return;
        from.value = code;
        from.dispatchEvent(new Event("change"));
      });
    }
    drawMenu();
    // The box's own words name the language, and a change here bubbles to Change's
    // listener, which says them again.
    from.addEventListener("change", drawMenu);
  })();

  /* And which language to read it into, remembered the same way. Both pickers are then
   * narrowed to what this account said on its profile: what it is learning, and what it
   * reads into.
   *
   * Redrawn from the lists rather than pruned. A picker that removed an option could
   * never put it back, so a language ticked on the profile page stayed missing here
   * until a reload. The narrowing waits for the account to answer, so the picker starts
   * as the page was built and settles a moment later. That is the right way round: the
   * server refuses a language the account may not have whatever this was showing, so
   * being briefly generous here costs nothing and being briefly wrong the other way
   * would hide a language from somebody who does read it.
   */
  (function () {
    var from = document.getElementById("from");
    var to = document.getElementById("to");
    if (!to) return;

    // The language the text is in is named alone, as the board draws it; how far along
    // it is goes under the box. The language read into keeps its stage beside it.
    function fill(select, rows, allowed, bare) {
      var was = select.value;
      select.textContent = "";
      rows.forEach(function (row) {
        if (allowed && allowed.indexOf(row.code) < 0) return;
        var option = document.createElement("option");
        option.value = row.code;
        option.textContent = bare ? row.name : row.name + " (" + row.label + ")";
        select.appendChild(option);
      });
      // Whatever was chosen may be a language this account no longer has; the first
      // that is left stands in for it.
      for (var n = 0; n < select.options.length; n++) {
        if (select.options[n].value === was) select.selectedIndex = n;
      }
    }

    if (window.TargumSync) {
      window.TargumSync.onChange(function () {
        fill(from, window.TARGUM_READING || [], window.TargumSync.learning(), true);
        fill(to, window.TARGUM_INTO || [], window.TargumSync.reads());
        // The note under the first picker is about whatever it now shows.
        from.dispatchEvent(new Event("change"));
      });
    }

    var was = lang.into();
    if (was) {
      for (var n = 0; n < to.options.length; n++) {
        if (to.options[n].value === was) to.selectedIndex = n;
      }
    }
    to.addEventListener("change", function () {
      if (to.value) lang.into(to.value);
    });
  })();

  // Nothing on this page is drawn from the word list, so there is nothing to redraw:
  // sync runs here only so the header can say who is signed in, and so that a browser
  // that lands here first still claims what it has been keeping.
  if (window.TargumSync) window.TargumSync.start();

  /* A paste's title: its first sentence where that is short enough to be one, and
     otherwise the words that fit, never half of one. "…ולחם טר" was the first sixty
     characters of a paste, cut through טרי (2026-09-27). */
  var PASTE_TITLE = 60;
  function pasteTitle(line) {
    var sentence = line.split(/[.!?׃]\s/)[0].replace(/[.!?׃]+$/, "");
    if (sentence.length <= PASTE_TITLE) return sentence;
    var head = line.slice(0, PASTE_TITLE + 1);
    return /\s/.test(head) ? head.replace(/\s+\S*$/, "") : head.slice(0, PASTE_TITLE);
  }

  /* Pasted text is a file like any other; the server has one door for a text and this
     is how something on a clipboard walks through it. Named for its first line, because
     a title is the one thing a paste has no way of carrying. */
  function fromPaste(text) {
    var first = text.split("\n").find(function (line) {
      return line.trim();
    });
    var name = pasteTitle((first || "pasted").trim()).replace(/[\\/:*?"<>|]+/g, " ");
    return {
      name: name + ".txt",
      // The escape rather than the character: a browser's own base64 refuses anything
      // above U+00FF, and most of the texts this page is for are not in Latin letters.
      content: btoa(unescape(encodeURIComponent(text))),
    };
  }

  function options() {
    return {
      to: lang.into(document.getElementById("to").value || "en"),
      from: document.getElementById("from").value || "",
      // Always. Being able to tap a word is most of what this is for, and a checkbox
      // asking whether you want that is a question nobody should have to answer.
      words: true,
      // Never from here. A glossary of the whole text is about half of what a build
      // costs and most of it is never read; words are looked up one at a time, from
      // the card, when you actually want one. `targum build --gloss` still buys the lot.
      gloss: false,
    };
  }

  function readFile(file) {
    return new Promise(function (resolve, reject) {
      var reader = new FileReader();
      reader.onload = function () {
        // Only the base64 payload, not the data: prefix in front of it.
        resolve(String(reader.result).split(",")[1]);
      };
      reader.onerror = reject;
      reader.readAsDataURL(file);
    });
  }

  // One blocking request covers fetching the text, reading it through, and the first
  // time a language is used, some setting up that only ever happens once. A single
  // unchanging line for all of that reads as a hang, so it keeps talking.
  //: Seconds before a wait says it is still going (design.md §14: slow is past 3 s).
  var SLOW = 3;

  //: Links that are a video or a podcast episode, where the wait is the whole file, not a page.
  var VIDEO_LINK = /^https?:\/\/([\w-]+\.)*(youtube\.com|youtu\.be|vimeo\.com|tiktok\.com|instagram\.com|facebook\.com|fb\.watch)\//i;
  var EPISODE_LINK = /^https?:\/\/([\w-]+\.)*(soundcloud\.com|spotify\.com|podcasts\.apple\.com)\//i;

  // "video", "recording" or "", for what this press is waiting on.
  function heard() {
    if (chosen) {
      var kinds = Array.prototype.map.call(chosen, medium);
      return kinds.indexOf("video") >= 0 ? "video" : kinds.indexOf("recording") >= 0 ? "recording" : "";
    }
    var typed = readGiven();
    if (typed.kind !== "link") return "";
    if (VIDEO_LINK.test(typed.text) || /^video:/i.test(typed.text)) return "video";
    return EPISODE_LINK.test(typed.text) ? "recording" : "";
  }

  function waiting() {
    var box = document.createDocumentFragment();
    var text = line(t("add.fetching", "We're reading it…"));
    var note = document.createElement("p");
    note.className = "hint plain";
    note.textContent = "";
    box.appendChild(text);
    box.appendChild(note);
    // Said for what is being waited on (2026-12-29). One line for everything guessed at
    // a long text or a new language over a YouTube link, where neither was true: a video
    // or a recording is fetched whole and gone through, and that is the minutes.
    var still = {
      video: t("add.still-video", "Still working. We fetch the whole video and go through it, which can take a few minutes."),
      recording: t(
        "add.still-recording",
        "Still working. We fetch the whole recording and go through it, which can take a few minutes."
      ),
      "": t("add.still-working", "Still working. A long text takes a little longer."),
    }[heard()];
    var started = Date.now();
    var timer = setInterval(function () {
      var seconds = Math.round((Date.now() - started) / 1000);
      if (!status.contains(note)) return clearInterval(timer);
      // Past three seconds a wait says so (design.md §14, slow): at twelve, a video's
      // first seconds of reading stood as one unchanging line (QA 2026-10-20).
      note.textContent = seconds < SLOW ? "" : still;
    }, 1000);
    return box;
  }

  go.onclick = function () {
    // A verse of the Torah typed into the box is a place to open, not a text to build or
    // look for (targum-internal#446). Asked here as well as while typing, because a press
    // can come before that answer has: unasked, "Genesis 12:1" was a search, and a
    // search is a turn of the conversation.
    var typedNow = given ? String(given.value || "").trim() : "";
    var askFirst = readGiven().kind !== "link" || /(^|\/\/|\.)sefaria\.org(\.il)?\//i.test(typedNow);
    if (!chosen && askFirst && typedNow.length >= 2 && !go.getAttribute("data-asked")) {
      go.disabled = true;
      ask("/already", { text: typedNow })
        .catch(function () {
          return null;
        })
        .then(function (entry) {
          if (entry && entry.opens) {
            window.location.href = keyed(entry.opens);
            return;
          }
          go.disabled = false;
          go.setAttribute("data-asked", "1");
          go.click();
          go.removeAttribute("data-asked");
        });
      return;
    }
    var payload = options();
    var prepared;
    posted = "";
    // What the last link was found to be is not what this press is pricing: a file
    // dropped after a link was priced under the link's facts.
    found = null;

    go.disabled = true;
    if (window.TargumFault) window.TargumFault.clear(given);
    say(waiting());

    /* Whatever the reader gave, and then — if they brought a translation — that too,
       read in the same way and sent alongside. */
    function withTranslation(body) {
      var typed = document.getElementById("pasted-translation");
      var text = typed ? typed.value.trim() : "";
      if (!theirs && text) {
        var file = fromPaste(text);
        body.translationName = file.name;
        body.translationContent = file.content;
        return Promise.resolve(body);
      }
      if (!theirs) return Promise.resolve(body);
      return readFile(theirs).then(function (content) {
        body.translationName = theirs.name;
        body.translationContent = content;
        return body;
      });
    }

    /* The transcript the reader brought for their recording, read the same way a
       translation is. */
    function withTranscript(body) {
      if (!spokenText) return Promise.resolve(body);
      return readFile(spokenText).then(function (content) {
        body.transcriptName = spokenText.name;
        body.transcriptContent = content;
        return body;
      });
    }

    var read = readGiven();
    if (chosen && inPieces(chosen)) {
      // A recording, a PDF, or the pictures of one text: up the chunked door, the
      // fields it answers with merged into the request, then priced.
      prepared = bringing
        .upload(chosen, function (share) {
          say(line(t("add.uploading", "We're uploading it… {share}%", { share: share })));
        })
        .then(function (sent) {
          // The same bytes were already imported: the reader is the answer.
          if (sent.reader) {
            window.location.href = keyed(
              "/reader/" + sent.reader.split("/").map(encodeURIComponent).join("/")
            );
            return { id: "" };
          }
          Object.keys(sent).forEach(function (name) {
            payload[name] = sent[name];
          });
          if (cameFrom) payload.came_from = cameFrom;
          say(waiting());
          return withTranscript(payload).then(function (body) {
            return ask("/prepare", body);
          });
        });
    } else if (chosen) {
      prepared = readFile(chosen[0]).then(function (content) {
        payload.name = chosen[0].name;
        payload.content = content;
        return withTranslation(payload).then(function (body) {
          return ask("/prepare", body);
        });
      });
    } else if (read.kind === "text" || read.kind === "few") {
      var file = fromPaste(read.text);
      payload.name = file.name;
      payload.content = file.content;
      prepared = withTranslation(payload).then(function (body) {
        return ask("/prepare", body);
      });
    } else if (read.kind === "description") {
      // A description is looked for in place (targum-internal#253). One turn of
      // conversation, on the rails every turn is on — the line under the box says so
      // before this press, and what it cost is said after. Nothing here is priced and
      // nothing is fetched: what comes back is titles and links, and the price arrives
      // only when the reader chooses one.
      go.disabled = false;
      return look(read.text);
    } else {
      // Words in another script are not a text targum reads, and an empty box is not
      // one either.
      if (read.kind !== "link") {
        go.disabled = false;
        // What to do instead, not the line under the box said a second time in red. It is
        // about what is in the box, so it is said under the box, the box outlined and
        // focus left in it (design.md §12, 2026-10-09). It was a card in the right-hand
        // column, which on a phone stood under the bar at the foot (QA 2026-10-20).
        refused(
          read.kind === "broken"
            ? BROKEN_SAID()
            : read.kind === "foreign"
              ? t("add.continue.foreign.beside", "Choose the language it's in beside Upload, then press Upload.")
              : t("add.continue.empty", "Paste a link or some {language}, or drop a file.", { language: named(adding()) })
        );
        return;
      }
      payload.source = read.text;
      // What is there, before what it costs (targum-internal#250). Metadata only, and
      // it never decides anything: a describe that fails or is refused is passed over
      // in silence and the price follows exactly as it did. The reader is told what the
      // link is while `/prepare` is still fetching it.
      var source = read.text;
      prepared = ask("/describe", { url: source, language: adding() })
        .then(function (said) {
          found = said && !said.error ? said : null;
          var block = foundBlock(found);
          // What was found goes above the waiting line, never in place of it:
          // `/prepare` can take minutes on a video, and a card with no line saying
          // more is coming read as finished with nothing to press.
          if (block) {
            var both = document.createDocumentFragment();
            both.appendChild(block);
            both.appendChild(waiting());
            say(both);
          }
        })
        .catch(function () {
          found = null;
        })
        .then(function () {
          // A YouTube address goes to /prepare like any other link. It was turned away
          // here while the box would not fetch one; now it does, and a page that still
          // refused would be refusing something that works.
          return withTranslation(payload).then(function (body) {
            return ask("/prepare", body);
          });
        });
    }

    prepared
      .then(function (job) {
        go.disabled = false;
        if (!job.id && !job.error && !job.blocked && !job.catalogue) return;
        if (job.error) {
          if (payload.source) cameFrom = payload.source;
          return refusedWith(job);
        }
        if (job.catalogue) return instead(job.catalogue);
        if (job.blocked) return refuse(job);
        offer(job);
      })
      .catch(function (why) {
        go.disabled = false;
        // Never the exception itself: "TypeError: Failed to fetch" is not a sentence
        // anybody should be handed (2026-09-14). But a sentence the upload door said —
        // a picture over its size, a protected file, a full recording allowance — is
        // the answer, and blaming the connection for it sent the reader to check their
        // wifi. `bringing.upload` rejects with the server's `error`, a string; a failed
        // fetch or a file the browser could not read rejects with an object. The post
        // form below already told the two apart (copy audit, 2026-09-28).
        if (typeof why === "string") return refuseBox(why);
        unreachable(function () {
          go.click();
        });
      });
  };

  function clock(seconds) {
    var whole = Math.round(seconds);
    var h = Math.floor(whole / 3600);
    var m = Math.floor((whole % 3600) / 60);
    var s = whole % 60;
    function two(n) {
      return (n < 10 ? "0" : "") + n;
    }
    return h ? h + ":" + two(m) + ":" + two(s) : m + ":" + two(s);
  }

  // Hours as a person says them: "6 hours 30 minutes", never "6.5" (2026-09-14). The
  // digital `clock` above is for a duration being played; this is for an allowance.
  function clockOf(hours) {
    var minutes = Math.round((Number(hours) || 0) * 60);
    var whole = Math.floor(minutes / 60);
    var rest = minutes % 60;
    var parts = [];
    if (whole) parts.push(tn("account.hours", whole, "{n} hour", "{n} hours"));
    if (rest || !whole) parts.push(tn("account.minutes", rest, "{n} minute", "{n} minutes"));
    return parts.join(" ");
  }

  /* The card's line of facts. Each is said only where the quote carries it: a state that
     arrived without one leaves it out rather than printing "undefined sentences" or
     "NaN:NaN" (targum-internal#158, where a brought post's card was the first to try). */
  //: `lengthSaid`: what was found already gave the length, so the card does not say it
  //: a second time (2026-10-01).
  function describe(job, lengthSaid) {
    var facts = [];
    if (job.language) facts.push(named(job.language));
    if (job.audio) {
      var box = document.createDocumentFragment();
      var said = facts.map(function (fact) {
        return document.createTextNode(fact);
      });
      var seconds = Number(job.seconds);
      if (!lengthSaid && isFinite(seconds) && seconds > 0) {
        var when = document.createElement("span");
        when.className = "clock";
        when.textContent = clock(seconds);
        said.push(when);
      }
      if (job.parts > 1) {
        said.push(document.createTextNode(tn("add.job.parts", job.parts, "{n} part", "{n} parts")));
      }
      said.forEach(function (one, n) {
        if (n) box.appendChild(document.createTextNode(" · "));
        box.appendChild(one);
      });
      return box;
    }
    if (job.chapters > 1) {
      facts.push(tn("add.job.chapters", job.chapters, "{n} chapter", "{n} chapters"));
    } else {
      if (job.pages > 1) facts.push(tn("add.job.pages", job.pages, "{n} page", "{n} pages"));
      if (job.segments > 0) facts.push(tn("add.job.sentences", job.segments, "{n} sentence", "{n} sentences"));
    }
    return document.createTextNode(facts.join(" · "));
  }

  //: What `/describe` said about the link now in the box, or null. Kept so the price,
  //: when it arrives, is drawn under it rather than over it (targum-internal#250).
  var found = null;

  /* What targum found at the end of a link, in plain words and before any price.
     `describe_source` has read this for the model since #126 — a video's length and
     whether anybody wrote its subtitles, an episode's own transcript, an article's
     minutes and how much of it this reader already knows — and the Add box showed a
     price and a title and nothing about what was being bought.

     Nothing here is a control: it is what the reader is about to pay for, said before
     they press. Facts only (2026-10-01): the server's advice sentences are written for
     the model — English whatever the page's language, "Hebrew" whatever is being added,
     and the credits the card says again under it — so the page does not show them. */
  function foundBlock(said) {
    if (!said || said.error) return null;
    var body = [];

    var facts = [];
    var medium = {
      video: t("add.found.video", "a video"),
      recording: t("add.found.recording", "a recording"),
      post: t("add.found.post", "a post"),
      article: t("add.found.article", "an article"),
    }[String(said.kind || "")];
    // A post is named by who posted it, and counted by its caption and its pictures,
    // which is what describe read (#715 P2-12): "a post" alone told the reader nothing.
    if (String(said.kind || "") === "post" && said.author) {
      medium = t("add.found.post-by", "a post by {who}", { who: String(said.author) });
    }
    if (medium) facts.push(medium);
    if (said.caption_words > 0) {
      facts.push(tn("add.found.caption-words", said.caption_words, "{n} word in the caption", "{n} words in the caption"));
    }
    if (said.pictures > 0) facts.push(tn("add.found.pictures", said.pictures, "{n} picture", "{n} pictures"));
    if (said.seconds) facts.push(clock(said.seconds));
    if (said.minutes) facts.push(tn("add.found.minutes", said.minutes, "{n} minute to read", "{n} minutes to read"));
    if (said.words) facts.push(tn("add.found.words", said.words, "{n} word", "{n} words"));
    if (said.licence) facts.push(String(said.licence));
    if (facts.length) {
      var line = document.createElement("p");
      line.className = "found-facts";
      line.textContent = facts.join(" · ");
      body.push(line);
    }

    // How much of it this reader already has, as an exact percentage and never a level:
    // the same sentence the quote card says (targum-internal#244, #560).
    var known = bringing && bringing.knownLine ? bringing.knownLine(said.known_share, said.known_estimated) : "";
    if (known) {
      var mine = document.createElement("p");
      mine.className = "found-known";
      mine.textContent = known;
      body.push(mine);
    }

    // A heading over nothing says the page is broken. An answer that carried no facts,
    // and no share — a route that fell over, a medium nothing is known about
    // — is passed over in silence, and the price follows as it always did.
    if (!body.length) return null;
    var box = document.createElement("div");
    box.className = "found";
    var head = document.createElement("p");
    head.className = "found-head";
    head.textContent = t("add.found", "What we found");
    box.appendChild(head);
    body.forEach(function (one) {
      box.appendChild(one);
    });
    return box;
  }

  function price(job) {
    return bringing.wait(job);
  }

  // This text is already in the library with a translation somebody published, which is
  // better than a machine one. Said before anything else happens.
  function instead(entry) {
    // The card is the answer to the line under the box (#715).
    answered();
    var box = document.createDocumentFragment();
    var head = document.createElement("p");
    head.className = "instead";
    // Built in the Library already, so it opens for nothing (beta review, 2026-11-03):
    // a pasted link to a shelf text is never priced. A published translation says that
    // instead, as before.
    var shelved = entry.shelved === true && !(entry.translations || []).length;
    // The title in bold wherever the sentence puts it: `{title}` marks the place.
    var sentence = shelved
      ? t("add.instead.shelved", "{title} is in the Library, ready to open. It uses none of your credits.")
      : tn(
          "add.instead",
          entry.translations.length,
          "{title} is already in the library, with a translation a person published. It'll read better than ours.",
          "{title} is already in the library, with {n} translations a person published. It'll read better than ours."
        );
    var at = sentence.indexOf("{title}");
    if (at < 0) at = 0;
    head.appendChild(document.createTextNode(sentence.slice(0, at)));
    var bold = document.createElement("b");
    bold.textContent = entry.title;
    langRun(bold, entry.title, entry.language);
    head.appendChild(bold);
    head.appendChild(document.createTextNode(sentence.slice(at).replace("{title}", "")));
    var row = document.createElement("div");
    row.className = "row";
    var go = document.createElement("button");
    go.type = "button";
    go.className = "btn filled";
    go.textContent = t("add.open-it", "Open");
    go.onclick = function () {
      // The text it just named, not the index it happens to sit on. Every catalogue text
      // has its own page now, so the button can go where it says it goes. A built one
      // opens straight into its reader (`/open/<id>`).
      window.location.href = shelved ? keyed("/open/" + entry.id) : keyed("/library/" + entry.id);
    };
    row.appendChild(go);
    var anyway = document.createElement("button");
    anyway.type = "button";
    anyway.className = "btn ghost";
    anyway.textContent = t("add.translate-anyway", "Translate it anyway");
    anyway.onclick = function () {
      // Deliberate, so it is asked for a second time rather than assumed.
      go.disabled = anyway.disabled = true;
      var payload = options();
      payload.force_machine = true;
      say(waiting());
      // The same two ways in as the first attempt. Re-sending only `source` meant a
      // dropped file could never take this branch: the override worked for a pasted
      // link and silently did nothing for an upload.
      var again;
      if (chosen && inPieces(chosen)) {
        // A recording, a PDF or pictures: up the chunked door again — the first
        // upload was gathered into the quote and cannot be named twice.
        again = bringing.upload(chosen).then(function (sent) {
          Object.keys(sent).forEach(function (name) {
            payload[name] = sent[name];
          });
          return ask("/prepare", payload);
        });
      } else if (chosen) {
        again = readFile(chosen[0]).then(function (content) {
          payload.name = chosen[0].name;
          payload.content = content;
          return ask("/prepare", payload);
        });
      } else if (readGiven().kind === "link") {
        payload.source = readGiven().text;
        again = ask("/prepare", payload);
      } else {
        var pastedAgain = fromPaste(readGiven().text);
        payload.name = pastedAgain.name;
        payload.content = pastedAgain.content;
        again = ask("/prepare", payload);
      }
      again
        .then(function (job) {
          if (job.error) return say(line(job.error), true);
          if (job.blocked) return refuse(job);
          offer(job);
        })
        .catch(function () {
          // A dropped connection used to leave both buttons dead with no way forward.
          go.disabled = anyway.disabled = false;
          say(line(t("add.could-not-send", "We couldn't send that. Try again.")), true);
        });
    };
    row.appendChild(anyway);
    head.appendChild(row);
    box.appendChild(head);
    say(box);
  }

  // The card's head, as the board draws it (UploadDesk, 2026-10-09): what it is in a
  // quiet line, then its title in the reading face, then how much of it is known.
  //: `knownSaid`: what was found already said how much of it is known.
  function titled(job, lengthSaid, knownSaid) {
    var head = document.createElement("div");
    head.className = "quote-head";
    var facts = describe(job, lengthSaid);
    if (facts.textContent) {
      var meta = document.createElement("p");
      meta.className = "quote-meta";
      meta.appendChild(facts);
      head.appendChild(meta);
    }
    // Its own direction, from its own letters: a Hebrew title stands at the right.
    var title = document.createElement("p");
    title.className = "quote-title";
    title.setAttribute("dir", "auto");
    if (job.language) title.setAttribute("lang", job.language);
    title.textContent = job.title || "";
    head.appendChild(title);
    // The show or channel, who presents it and who makes it, in a quiet line, as Home's
    // waiting card says them (targum-internal#691, #715).
    var from = [job.show, job.presenter, job.by].filter(function (one, at, all) {
      return one && one !== job.title && all.indexOf(one) === at;
    });
    if (from.length) {
      var who = document.createElement("p");
      who.className = "quote-from";
      from.forEach(function (one, at) {
        if (at) who.appendChild(document.createTextNode(" \u00b7 "));
        var name = document.createElement("bdi");
        name.textContent = one;
        who.appendChild(langRun(name, one, job.language));
      });
      head.appendChild(who);
    }
    var known = !knownSaid && bringing && bringing.knownLine ? bringing.knownLine(job.known_share, job.known_estimated) : "";
    if (known) {
      var mine = document.createElement("p");
      mine.className = "quote-known";
      mine.textContent = known;
      head.appendChild(mine);
    }
    return head;
  }

  // Too long or too expensive to translate, said plainly rather than by failing.
  function refuse(job) {
    answered();
    var box = document.createDocumentFragment();
    var head = titled(job);
    box.appendChild(head);
    // A panel in place of the price: the sentence, the one way on (Top up greyed, or
    // the library) and what still works (design.md §12, 2026-10-09).
    if (window.TargumFault && job.blocked) {
      box.appendChild(window.TargumFault.refusal(job.blocked, job.fact, job.act));
      say(box);
      return;
    }
    var why = document.createElement("span");
    why.className = "cost";
    why.textContent = job.blocked || "";
    box.appendChild(why);
    say(box, true);
  }

  // The cost is shown before anything is spent, the same gate the command line uses.
  function offer(job) {
    quoted = holding();
    if (understood) understood.hidden = true;
    var box = document.createDocumentFragment();
    // What was found stays above what it costs: the reader read it while the price was
    // being worked out, and it should not vanish the moment the price lands.
    // What was found stays on the card, under its title: the reader read it while the
    // price was being worked out, and it should not vanish the moment the price lands.
    var was = foundBlock(found);
    // How much is known is said once: by what was found where it said it, and by the
    // card otherwise. A video's or a recording's lookup carries no share, and the card's
    // own 87% was hidden behind it (#715).
    var head = titled(job, !!(was && found.seconds), !!(was && was.querySelector(".found-known")));
    box.appendChild(head);
    if (was) box.appendChild(was);

    // A text that arrived as pages: its first lines as read, and how many it could
    // not read cleanly, so the reader sees what will be built before pressing.
    if (job.excerpt && job.excerpt.length) {
      var lines = document.createElement("p");
      lines.className = "excerpt";
      lines.setAttribute("lang", job.language || "he");
      lines.setAttribute("dir", scriptOf(job.language || "he").rtl ? "rtl" : "ltr");
      job.excerpt.forEach(function (read, n) {
        if (n) lines.appendChild(document.createElement("br"));
        var bdi = document.createElement("bdi");
        bdi.textContent = read;
        lines.appendChild(bdi);
      });
      box.appendChild(lines);
    }
    if (job.doubtful > 0) {
      box.appendChild(
        line(tn("add.doubtful", job.doubtful, "We couldn't read {n} line clearly.", "We couldn't read {n} lines clearly."))
      );
    }

    // How long until it opens.
    var cost = document.createElement("p");
    cost.className = "cost";
    cost.textContent = price(job);
    box.appendChild(cost);

    // What the press spends, and beside it what is left with the rate (design.md §12,
    // 2026-09-23: the rate goes wherever a balance is), then that nothing is spent yet.
    var spend = document.createElement("div");
    spend.className = "quote-spend";
    var spends = bringing.uses(job);
    if (spends) {
      var uses = document.createElement("span");
      uses.className = "cost uses";
      uses.textContent = spends;
      spend.appendChild(uses);
    }
    if (balance) {
      var left = document.createElement("span");
      left.className = "quote-left";
      left.textContent = tn("add.quote.left", balance.credits, "{n} left this month", "{n} left this month");
      spend.appendChild(left);
    }
    box.appendChild(spend);
    var until = document.createElement("p");
    until.className = "quote-until";
    until.textContent =
      (balance ? t("add.quote.rate", "That's about {clock} of audio.", { clock: clockOf(balance.hours) }) + " " : "") +
      t("add.quote.until", "Nothing is used until you confirm.");
    box.appendChild(until);

    var row = document.createElement("div");
    row.className = "row";
    var confirm = document.createElement("button");
    confirm.type = "button";
    confirm.className = "btn filled confirm";
    confirm.textContent = t("add.confirm", "Confirm");
    confirm.onclick = function () {
      // Held down until the server answers: the press is what spends, and a second
      // press while the first was in flight had nothing to tell it the first had landed.
      confirm.disabled = true;
      ask("/build", { id: job.id })
        .then(function (state) {
          if (state.error) return say(line(state.error), true);
          if (state.blocked) return refuse(state);
          watch(job, state);
        })
        .catch(function () {
          // The card stays, so the press can be tried again where it was.
          confirm.disabled = false;
          if (!status.querySelector(".could-not-send")) {
            var oops = line(t("add.could-not-send", "We couldn't send that. Try again."));
            oops.className = "could-not-send";
            status.appendChild(oops);
          }
        });
    };
    row.appendChild(confirm);
    // Cancel puts the card away and leaves the box as it was: nothing was spent.
    var cancel = document.createElement("button");
    cancel.type = "button";
    cancel.className = "btn ghost outline cancel";
    cancel.textContent = t("add.cancel", "Cancel");
    cancel.onclick = function () {
      status.hidden = true;
      oneFilled();
      status.textContent = "";
      quoted = null;
      go.disabled = false;
      settle();
    };
    row.appendChild(cancel);
    box.appendChild(row);
    if (job.pictures_offered > 0) {
      var also = document.createElement("div");
      also.className = "row";
      also.appendChild(readPictures(job.pictures_offered, true, job.pictures_are === "pages"));
      box.appendChild(also);
    }
    say(box);
  }

  /* An Instagram post read from its caption, with pictures it did not read. Offered and
     never run unasked: this press is the consent, and it sends the link again with the
     pictures asked for, to be read and quoted like pictures brought in by hand
     (targum-internal#255). */
  /* `also` where something was read already — a post's caption — and the pictures
     are more of it; not where the pictures are all there is. `pages` for a scanned PDF,
     whose pictures are its pages and are called so (copy audit, 2026-09-28). */
  function readPictures(count, also, pages) {
    var more = document.createElement("button");
    more.type = "button";
    more.className = "btn ghost";
    more.textContent = pages
      ? tn("add.read-pages", count, "Read the page", "Read the {n} pages")
      : also
        ? tn("add.read-pictures", count, "Also read the picture", "Also read the {n} pictures")
        : tn("add.read-pictures-only", count, "Read the picture", "Read the {n} pictures");
    more.onclick = function () {
      more.disabled = true;
      var payload = options();
      if (posted) {
        // A post the reader brought: the same post again, by the job that holds its
        // pictures, rather than a link in the box.
        payload.brought = {};
        payload.again = posted;
      } else {
        payload.source = readGiven().text;
      }
      payload.pictures = true;
      say(waiting());
      ask("/prepare", payload)
        .then(function (job) {
          if (posted && job.id) posted = job.id;
          if (job.error) return say(line(job.error), true);
          if (job.blocked) return refuse(job);
          offer(job);
        })
        .catch(function () {
          more.disabled = false;
          say(line(t("add.could-not-send", "We couldn't send that. Try again.")), true);
        });
    };
    return more;
  }

  // A refusal that has a way forward on the card: a post whose words are all in its
  // pictures says so, with the one button that reads them.
  function refusedWith(job) {
    if (!(job.pictures_offered > 0)) {
      // A post on a platform we could not fetch it from, this time or at all: the
      // refusal says so, and the form beside it takes the post by hand.
      if (!posted && POST_LINK.test(cameFrom)) {
        var why = document.createDocumentFragment();
        why.appendChild(line(job.error));
        var way = document.createElement("div");
        way.className = "row";
        var bring = document.createElement("button");
        bring.type = "button";
        // The desk's tonal press: it was a bare <button>, drawn by the browser.
        bring.className = "btn tonal";
        bring.textContent = t("add.page.bring-a-post", "Bring a post");
        var link = cameFrom;
        bring.onclick = function () {
          postForm.open(link);
        };
        way.appendChild(bring);
        why.appendChild(way);
        return say(why, true);
      }
      return posted ? say(line(job.error), true) : refuseBox(job.error);
    }
    var box = document.createDocumentFragment();
    box.appendChild(line(job.error));
    var row = document.createElement("div");
    row.className = "row";
    row.appendChild(readPictures(job.pictures_offered, false, job.pictures_are === "pages"));
    box.appendChild(row);
    say(box, true);
  }

  function plain(message) {
    return bringing.plain(message);
  }

  /* The wait for a build, on the card it was priced on (QA 2026-10-20, targum-internal#466).

     It was a line and a bar: the title went the moment Confirm was pressed, a build
     waiting its turn said "We're getting it ready…" with nothing behind it, a build the
     rails stopped mid-way (`blocked`) was asked after every 700 ms for ever, and a
     dropped connection threw on every ask. It is now what a pressed card in the
     conversation is (design.md §12, "A pressed card follows its build", 2026-10-10),
     followed by the same `TargumBring.follow`: the title kept, the stage in words or the
     queue it is in, the desk's building meter, the server's own line about it (`said`,
     the one `check_job` gives a host), and where it will be. Done, it opens by itself,
     as Upload always has. Failed or refused, it says so on the card, with the way on. */
  function watch(job, first) {
    answered();
    var box = document.createDocumentFragment();
    box.appendChild(titled(job, false, true));

    var progress = document.createElement("div");
    progress.className = "wait";
    var stage = document.createElement("p");
    stage.className = "wait-stage";
    // Said when the stage changes; the meter carries the count.
    stage.setAttribute("aria-live", "polite");
    progress.appendChild(stage);
    var bar = document.createElement("span");
    bar.className = "meter is-building wait-meter";
    bar.setAttribute("role", "progressbar");
    bar.setAttribute("aria-label", t("building.stage.progress", "How much is ready"));
    bar.setAttribute("aria-valuemin", "0");
    bar.setAttribute("aria-valuemax", "100");
    var fill = document.createElement("span");
    bar.appendChild(fill);
    progress.appendChild(bar);
    var said = document.createElement("p");
    said.className = "wait-said";
    said.hidden = true;
    progress.appendChild(said);
    // Cancel (targum-internal#694): this build's own, and each of the reader's builds
    // ahead of it; how many ahead are other people's, which only they can cancel. Drawn
    // again only when what can be pressed changes, so an open question is not wiped by
    // the next poll.
    var cancelling = document.createElement("div");
    cancelling.className = "wait-cancel";
    progress.appendChild(cancelling);
    var cancelDrawn = "";
    box.appendChild(progress);

    var note = document.createElement("p");
    note.className = "wait-note";
    note.textContent = t("add.wait.note", "We'll open it here when it's ready. It'll be in Your targums too.");
    box.appendChild(note);
    say(box);

    function draw(state) {
      var behind = Number(state.behind) || 0;
      // A stage can count what it has done before it knows the total, and done over
      // nothing read "Infinity%": no total, no percentage.
      var total = Number(state.total) || 0;
      var done = Math.min(Number(state.done) || 0, total);
      // Waiting behind others is said once, by the server's own line where it sent one
      // (#715): the stage said it again in other words.
      var behindSaid = state.stage === "queued" && behind > 0;
      stage.textContent =
        behindSaid
          ? state.said
            ? ""
            : tn("add.wait.behind", behind, "Waiting behind {n} text", "Waiting behind {n} texts")
          : done && total > 0
            ? t("add.getting-ready.share", "We're getting it ready… {share}%", { share: Math.round((done / total) * 100) })
            : plain(state.message) || t("add.getting-ready", "We're getting it ready…");
      // A sliver while nothing is counted yet, as the card in the conversation draws
      // it, so the meter reads as begun rather than as empty.
      var share = total > 0 ? Math.max(0.04, done / total) : 0.04;
      fill.style.setProperty("--done", String(share));
      bar.setAttribute("aria-valuenow", String(Math.round(share * 100)));
      said.textContent = state.said || "";
      said.hidden = !state.said;
      drawCancel(state);
    }

    function drawCancel(state) {
      var undo = window.TargumCancel;
      if (!undo) return;
      var ahead = (state.ahead || []).map(function (one) {
        return [one.id, one.stage, Boolean(one.cancellable), Boolean(one.stopping)].join(":");
      });
      var now = [state.stage, Boolean(state.cancellable), Boolean(state.stopping), ahead.join(","), state.ahead_others || 0].join("|");
      if (now === cancelDrawn) return;
      cancelDrawn = now;
      cancelling.textContent = "";
      var others = state.stage === "queued" ? undo.ahead(state, { changed: function () { cancelDrawn = ""; } }) : null;
      if (others) cancelling.appendChild(others);
      var own = undo.control({
        id: job.id,
        title: job.title,
        metered: state.metered === undefined ? job.metered : state.metered,
        stage: state.stage,
        cancellable: state.cancellable,
        stopping: state.stopping,
      });
      if (own) cancelling.appendChild(own);
    }

    function stop(state) {
      progress.textContent = "";
      note.textContent = "";
      note.hidden = true;
      // A failure says its reason, `why`, rather than `said`, which puts "We couldn't
      // get it ready" in front of a reason that most often says it couldn't again
      // (#715 P2-12): the card is already the failure, and Try again is under it.
      var failedWhy = state.stage === "failed" && state.why ? state.why : "";
      var sentence = state.blocked || failedWhy || state.said || state.error || t("bring.cannot", "We can't get this ready right now.");
      if (window.TargumFault && state.blocked && (state.fact || state.act)) {
        progress.appendChild(window.TargumFault.refusal(state.blocked, state.fact, state.act));
        return;
      }
      var why = line(sentence);
      why.className = "fault-marked";
      progress.appendChild(why);
      // The way on: price it again, which spends nothing until Confirm.
      var row = document.createElement("div");
      row.className = "row";
      var again = document.createElement("button");
      again.type = "button";
      again.className = "btn tonal";
      again.textContent = t("fault.try-again", "Try again");
      again.onclick = function () {
        quoted = null;
        go.click();
      };
      row.appendChild(again);
      progress.appendChild(row);
    }

    function opening(state) {
      var door = keyed("/reader/" + String(state.reader).split("/").map(encodeURIComponent).join("/"));
      progress.textContent = "";
      var ready = line(t("add.wait.opening", "It's ready. We're opening it…"));
      ready.className = "wait-stage";
      ready.setAttribute("role", "status");
      progress.appendChild(ready);
      // In case the page is slow to go: the press is there too.
      var open = document.createElement("a");
      open.className = "btn filled";
      open.href = door;
      open.textContent = t("add.wait.open", "Open it");
      progress.appendChild(open);
      note.hidden = true;
      oneFilled();
      // A cover, only where this viewer may draw one, and never waited on: it is a
      // picture for the shelf and nobody should wait on a picture to start reading
      // (#715 P2-12). `/cover` is the operator's (design.md §12, "Draw cover is the
      // operator's"), so a reader's page does not ask it; the operator's ask is sent
      // `keepalive`, so it outlives the page it was asked from, for the one text built.
      var name = String(state.reader || "").split("/")[0];
      if (name && mayDraw) {
        try {
          fetch(keyed("/cover"), {
            method: "POST",
            headers: keyHeaders({ "Content-Type": "application/json" }),
            body: JSON.stringify({ name: name }),
            keepalive: true,
          }).catch(function () {});
        } catch (e) {
          /* A browser without keepalive: the shelf's own Draw cover is still there. */
        }
      }
      window.location.href = door;
    }

    draw(first && first.stage ? first : { stage: "queued" });
    if (window.TargumBuilding && window.TargumBuilding.ask) window.TargumBuilding.ask();
    return bringing
      .follow(job.id, function (state) {
        if (bringing.underWay(state)) draw(state);
      })
      .then(function (end) {
        if (end.stage === "done" && end.reader) return opening(end);
        if (end.stage === "cancelled") {
          // Cancelled while it waited, or stopped (targum-internal#694): the server's
          // own line says which, and whether anything was used.
          progress.textContent = "";
          var over = line(end.said || t("building.cancel.cancelled", "Cancelled. Nothing was used."));
          over.className = "wait-stage";
          over.setAttribute("role", "status");
          progress.appendChild(over);
          // And the way on (design.md §14.1, #715): the box again, for something else.
          var next = document.createElement("div");
          next.className = "row";
          var again = document.createElement("button");
          again.type = "button";
          again.className = "btn tonal again";
          again.textContent = t("add.wait.again", "Upload something else");
          again.onclick = function () {
            status.hidden = true;
            status.textContent = "";
            quoted = null;
            go.disabled = false;
            if (given) given.value = "";
            oneFilled();
            settle();
            if (given && given.focus) given.focus();
          };
          next.appendChild(again);
          progress.appendChild(next);
          note.hidden = true;
          return;
        }
        if (end.error || end.blocked || end.stage === "failed" || end.stage === "blocked") return stop(end);
        // Lost sight of it: the connection went, or the server stopped answering. The
        // build goes on without this page, and the note says where it will be.
        progress.textContent = "";
        var lost = line(t("add.wait.lost", "We can't see how it's going right now. It's still being made, and it'll be in Your targums."));
        lost.className = "wait-stage";
        progress.appendChild(lost);
        var yours = document.createElement("a");
        yours.className = "btn text";
        yours.href = keyed("/");
        yours.textContent = t("add.wait.yours", "Your targums");
        progress.appendChild(yours);
        note.hidden = true;
      });
  }

  /* --- a post, brought by hand ---------------------------------------------
   *
   * targum-internal#158. A post targum cannot fetch — X while its door is shut, one
   * behind a login, one saved on a phone — is typed in: who posted it, what it says,
   * its pictures or its video, and its link where the reader has it. It arrives as a
   * pasted post does. The form takes the box's place while it is open, so the page
   * keeps one filled button, and Back puts the box back as it was.
   *
   * Continue quotes it, as the box's Continue does, and spends nothing: the pictures
   * go up and are kept, and their words are read only from the card's own button.
   */
  (function () {
    var form = document.getElementById("post-form");
    var open = document.getElementById("post-open");
    var box = document.getElementById("bring-box");
    if (!form || !open || !box) return;
    var where = document.getElementById("post-where");
    var handle = document.getElementById("post-handle");
    var name = document.getElementById("post-name");
    var words = document.getElementById("post-words");
    var link = document.getElementById("post-link");
    var field = document.getElementById("post-file");
    var listed = document.getElementById("post-files");
    var sending = document.getElementById("post-go");
    var files = [];
    var platform = "instagram";

    function choose(which) {
      platform = which;
      Array.prototype.forEach.call(where.querySelectorAll(".segment"), function (one) {
        one.setAttribute("aria-pressed", one.getAttribute("data-platform") === which ? "true" : "false");
      });
    }
    Array.prototype.forEach.call(where.querySelectorAll(".segment"), function (one) {
      one.addEventListener("click", function () {
        choose(one.getAttribute("data-platform"));
      });
    });

    // A link says where it was posted, so the switch follows it.
    function follow() {
      var host = (/^https?:\/\/([^/?#]+)/i.exec(link.value.trim()) || [])[1] || "";
      host = host.toLowerCase().replace(/^(www|m|mobile|vm)\./, "");
      if (host === "x.com" || host === "twitter.com") choose("x");
      else if (host === "instagram.com") choose("instagram");
      else if (host === "tiktok.com") choose("tiktok");
    }
    link.addEventListener("input", follow);

    function show(on) {
      form.hidden = !on;
      box.hidden = on;
      open.setAttribute("aria-expanded", on ? "true" : "false");
      if (on) {
        status.hidden = true;
        oneFilled();
        handle.focus();
      } else {
        open.focus();
      }
    }
    open.onclick = function () {
      show(true);
    };
    document.getElementById("post-back").onclick = function () {
      show(false);
    };
    postForm.open = function (address) {
      if (address) {
        link.value = address;
        follow();
      }
      show(true);
    };

    function isFilm(file) {
      return MOVING.test(file.name);
    }

    function drawn() {
      listed.textContent = "";
      files.forEach(function (file, n) {
        var li = document.createElement("li");
        li.className = "given-file";
        var label = document.createElement("span");
        label.className = "given-file-name";
        label.textContent = file.name;
        li.appendChild(label);
        var meta = document.createElement("span");
        meta.className = "given-file-meta";
        meta.textContent = sized([file]);
        li.appendChild(meta);
        var x = document.createElement("button");
        x.type = "button";
        x.className = "given-file-x";
        x.setAttribute("aria-label", t("add.remove", "Remove {file}", { file: file.name }));
        x.textContent = "×";
        x.onclick = function () {
          files.splice(n, 1);
          drawn();
        };
        li.appendChild(x);
        listed.appendChild(li);
      });
      listed.hidden = !files.length;
    }

    document.getElementById("post-choose").onclick = function () {
      field.click();
    };
    // Added to what is there, in the order chosen: a post's pictures are often picked
    // one at a time.
    field.onchange = function () {
      Array.prototype.forEach.call(field.files || [], function (file) {
        files.push(file);
      });
      field.value = "";
      drawn();
    };

    function stop(said) {
      sending.disabled = false;
      say(line(said), true);
    }

    sending.onclick = function () {
      var told = {
        platform: platform,
        handle: handle.value.trim().replace(/^@+/, ""),
        name: name.value.trim(),
        text: words.value.trim(),
        link: link.value.trim(),
      };
      // Said here before anything goes up; the server says the same again.
      if (!told.handle) return stop(t("add.post.no-handle", "Add the handle it was posted under."));
      if (!told.text && !files.length) {
        return stop(t("add.post.empty", "Paste what the post says, or add its pictures or its video."));
      }
      var films = files.filter(isFilm);
      if (films.length && (films.length > 1 || files.length > 1)) {
        return stop(t("add.post.media", "Add either its pictures or a single video."));
      }
      sending.disabled = true;
      posted = "";
      var payload = options();
      payload.brought = told;
      var up = files.length
        ? bringing.upload(files, function (share) {
            say(line(t("add.uploading", "We're uploading it… {share}%", { share: share })));
          })
        : Promise.resolve({});
      up.then(function (sent) {
        // The same video was already brought and built: the reader is the answer, as
        // it is from the box.
        if (sent.reader) {
          window.location.href = keyed("/reader/" + sent.reader.split("/").map(encodeURIComponent).join("/"));
          return null;
        }
        Object.keys(sent).forEach(function (key) {
          if (key === "uploads" || key === "upload") payload[key] = sent[key];
        });
        say(waiting());
        return ask("/prepare", payload);
      })
        .then(function (job) {
          sending.disabled = false;
          if (!job) return;
          if (job.id) posted = job.id;
          if (job.error) return job.pictures_offered > 0 ? refusedWith(job) : stop(job.error);
          if (job.blocked) return refuse(job);
          offer(job);
        })
        .catch(function (why) {
          // A sentence the upload door said, or else the connection.
          if (typeof why === "string") return stop(why);
          sending.disabled = false;
          unreachable(function () {
            sending.click();
          });
        });
    };
  })();

  /* --- arriving with a link already in hand ---------------------------------
   *
   * The weekly's sources each carry a "Read the whole thing", which is this page with
   * the article's address in the query. Signed out it goes to the door first and comes
   * back here afterwards, so the address has to survive the round trip — which it does,
   * because it rides in the URL rather than in anything this page remembers.
   *
   * Only http and https are accepted. The address came from somebody else's feed, and
   * `javascript:` in a field that is later fetched or rendered is exactly the thing that
   * `facts.canonical` refuses at the other end; refused here too, because a query string
   * is typed by whoever sends the link and not only by us.
   */
  (function () {
    if (!given || !window.URLSearchParams) return;
    var asked = new URLSearchParams(window.location.search).get("source");
    if (!asked) return;
    var url;
    try {
      url = new URL(asked, window.location.href);
    } catch (error) {
      return;
    }
    if (url.protocol !== "http:" && url.protocol !== "https:") return;
    given.value = url.href;
    settle();
  })();

  /* --- arriving from a phone's Share menu -----------------------------------
   *
   * Share > targum posts to `/share`, which sends a link on as `?source=` above and any
   * other text here, after the `#`, so the reader's words never reach the server until
   * they press Upload (design.md §12, "Share > targum lands in Add", 2026-10-27). The
   * box holds it and nothing is pressed: the build still waits for Confirm.
   */
  (function () {
    if (!given) return;
    var hash = window.location.hash;
    if (hash.indexOf("#shared=") !== 0) return;
    var text;
    try {
      text = decodeURIComponent(hash.slice("#shared=".length));
    } catch (error) {
      return;
    }
    // Off the address, so a reload or a copied link does not bring it back.
    if (window.history && window.history.replaceState) {
      window.history.replaceState(null, "", window.location.pathname + window.location.search);
    }
    if (!text) return;
    given.value = text;
    settle();
  })();

  /* Install, where the browser offers it: once installed, targum is in the phone's Share
     menu. The browser's own bar is held back, so the offer is this one line and only on
     the page it is about. */
  (function () {
    var line = document.getElementById("share-menu");
    var press = document.getElementById("share-install");
    if (!line || !press) return;
    var offered = null;
    window.addEventListener("beforeinstallprompt", function (event) {
      event.preventDefault();
      offered = event;
      line.hidden = false;
    });
    window.addEventListener("appinstalled", function () {
      offered = null;
      line.hidden = true;
    });
    press.addEventListener("click", function () {
      if (!offered) return;
      offered.prompt();
      offered = null;
      line.hidden = true;
    });
  })();

  // Change stays open for whoever opened it last; otherwise the box says what it holds.
  var wasOpen = false;
  try {
    wasOpen = localStorage.getItem(OPENED) === "open";
  } catch (e) {
    wasOpen = false;
  }
  if (wasOpen) openChoices(true);
  else settle();

  /* --- what the hours are, before any are spent ---------------------------- */

  /* targum-internal#299. The page already said "a recording or a video uses some of your
     hours" and never what those hours were, so the first time most readers met the
     number was the month they ran out of it. `/account/me` has carried it since #237.

     Time, not price: the plan is eight hours, and dollars are not a thing a reader
     should have to think about to decide whether to paste a link. And the library is
     named here as costing none of them, because the sentence above is about limits and
     somebody reading it quickly could take the whole page to be metered. */
  var hoursLine = document.getElementById("hours");
  //: Whether this viewer may draw a cover (`/account/me`'s `covers`): the operator only.
  var mayDraw = false;
  meOnce(keyed("/account/me"), { credentials: "same-origin" })
    .then(function (answer) {
      return answer.ok ? answer.json() : null;
    })
    .then(function (me) {
      mayDraw = !!(me && me.covers);
    })
    .catch(function () {});
  //: What is left this month, for the card a press is priced on: credits and hours.
  var balance = null;
  if (hoursLine) {
    meOnce(keyed("/account/me"), { credentials: "same-origin" })
      .then(function (answer) {
        return answer.ok ? answer.json() : null;
      })
      .then(function (me) {
        var hours = me && me.hours;
        // No allowance to quote: an admin, or a machine somebody runs themselves. Saying
        // nothing is right — an unmetered reader told about a limit would be told a
        // thing that is not true of them.
        if (!hours || typeof hours.allowed !== "number") return;
        var left = Math.max(0, hours.allowed - (hours.used || 0));
        /* A balance is credits, and one credit is one minute of audio or video
           (design.md §12, 2026-09-23). The rate travels with the number, so nobody has
           to hold the conversion in their head — and the decimal goes with it: "6.5 of
           your 8 hours" was a number nobody reads as six hours thirty. */
        var spare = Math.round(left * 60);
        if (left <= 0 && window.TargumFault) {
          // Spent: a panel with Top up, greyed until there is somewhere to pay, and what
          // still works beside it (design.md §12, 2026-10-09).
          hoursLine.hidden = true;
          var plan = me.plan || {};
          // Free, with plans on: the plan is the way on, never Top up (design.md §12, "A
          // free reader meets the plan where they reach for it", 2026-10-09).
          var spent = plan.on && plan.plan === "free"
            ? window.TargumFault.upgrade(
                t("fault.plan.used", "You've used this month's free credits."),
                hours.ends ? t("fault.plan.fact", "They reset on {date}.", { date: hours.ends }) : ""
              )
            : window.TargumFault.refusal(
            t("add.credits.none", "You've used all your credits this month. Top up, or they reset on {date}.", {
              date: hours.ends || "",
            }),
            t("add.credits.none.fact", "The library still opens"),
            "top-up"
          );
          spent.classList.add("credits-spent");
          hoursLine.parentNode.insertBefore(spent, hoursLine.nextSibling);
          return;
        }
        if (left > 0) {
          // Said on the card a press is priced on, with its rate (the board's preview),
          // rather than in a line on the page before anything is priced.
          balance = { credits: spare, hours: left };
          return;
        }
        hoursLine.textContent = t(
          "add.credits.none",
          "You've used all your credits this month. Top up, or they reset on {date}.",
          { date: hours.ends || "" }
        );
        hoursLine.hidden = false;
      })
      .catch(function () {
        /* The page works without it; a line that could not be fetched is no line. */
      });
  }

  /* --- getting about ------------------------------------------------------- */

  Array.prototype.forEach.call(document.querySelectorAll(".site-nav a, .to-library"), function (link) {
    link.href = keyed(link.getAttribute("href"));
  });
})();
