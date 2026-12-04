/* The daf (targum-internal#775; design.md §12, 2026-12-01). The reader is the same reader:
 * every word is drawn by reader.js and answers its tap there, and is saved to its list
 * there. This only moves the page's own nodes into the shape Vilna printed.
 *
 * On a desk each amud is laid out by daf-renderer (vendored, MIT): the Gemara down the
 * centre, Rashi in the inner margin and Tosafot in the outer, flowing as printed. The
 * renderer measures HTML strings; once it has, the strings it drew are swapped for the
 * real nodes, which are the same text, and the page is measured again as it is drawn
 * (`fit`), since the renderer's sums are an estimate. A comment taken out of its
 * verse is wrapped in a shell that carries the verse's id (`.pair.daf-shell`), because
 * every word finds its row by the `.pair` it stands in.
 *
 * A line's number opens Steinsaltz on that line: a column at the end side on a desk, a
 * sheet on a phone. A comment's catchword, tapped, lights the Gemara words it quotes,
 * matched by rule: the longest run of the line's words that the catchword spells.
 * On a phone the Gemara is the spine, and a line's comments open in the same sheet.
 */
(function () {
  "use strict";
  var body = document.body;
  if (!body.classList.contains("daf")) return;
  var main = document.getElementById("reader");
  if (!main) return;
  var reader = window.targumReader || {};
  var DESK = window.matchMedia ? window.matchMedia("(min-width: 48rem)") : { matches: true };
  var MARKS = /[֑-ׇ]/g;
  // A catchword cut short says so, and the words it stands for are not on the line.
  var SHORTENED = ["וכו", "וגו"];
  var NOT_LETTERS = /[^א-ת]/g;
  var FINALS = { "ך": "כ", "ם": "מ", "ן": "נ", "ף": "פ", "ץ": "צ" };
  function t(key, english) {
    var said = window.TargumStrings;
    return said && said.t ? said.t(key, english) : english;
  }

  function letters(text) {
    return String(text || "")
      .replace(MARKS, "")
      .replace(NOT_LETTERS, "")
      .replace(/[ךםןףץ]/g, function (c) {
        return FINALS[c];
      });
  }

  // -- what the page holds --------------------------------------------------------

  var pairs = Array.prototype.slice.call(main.querySelectorAll(":scope > .pair"));
  function companion(pair, who) {
    return pair.querySelector('.beside > .cmp[data-companion^="' + who + '"]');
  }
  function hasText(cell) {
    return !!cell && !cell.classList.contains("empty") && /\S/.test(cellText(cell));
  }
  function cellText(cell) {
    var text = cell.querySelector(".cmp-text");
    return text ? text.textContent : "";
  }
  /* The verse's commentaries that stand outside it now, in a margin or in Steinsaltz's
   * panel, named on the verse for reader.js, which draws a verse's marks again after a
   * word is marked and finds its commentaries inside it. A word marked in a margin kept
   * its old shade until the page was opened again (David, 2026-12-03). */
  var cmps = pairs.map(function (pair) {
    return Array.prototype.slice.call(pair.querySelectorAll(".beside > .cmp"));
  });
  function name() {
    pairs.forEach(function (pair, n) {
      pair.__targumBeside = cmps[n]
        .filter(function (cell) {
          return !cell.hidden && !pair.contains(cell);
        })
        .map(function (cell) {
          return cell.querySelector(".cmp-text");
        })
        .filter(Boolean);
    });
  }
  // The amudim, each its heading and its lines.
  function amudim() {
    var out = [];
    pairs.forEach(function (pair) {
      if (pair.classList.contains("head") || !out.length) out.push({ head: null, lines: [] });
      var current = out[out.length - 1];
      if (pair.classList.contains("head")) current.head = pair;
      else if (pair.classList.contains("verse")) current.lines.push(pair);
    });
    return out.filter(function (amud) {
      return amud.lines.length;
    });
  }
  function sideOf(amud) {
    var ref = amud.lines[0].getAttribute("data-ref") || "";
    var found = /(\d+)([ab]):/.exec(ref);
    return found ? found[2] : "a";
  }

  // -- the desk: the Vilna shape ----------------------------------------------------

  var homes = []; // where each moved node came from, so it can go back
  function remember(node) {
    homes.push({ node: node, parent: node.parentNode, next: node.nextSibling });
  }
  function restore() {
    for (var n = homes.length - 1; n >= 0; n--) {
      var home = homes[n];
      if (home.parent) home.parent.insertBefore(home.node, home.next);
    }
    homes = [];
    Array.prototype.forEach.call(document.querySelectorAll(".daf-page"), function (page) {
      page.parentNode.removeChild(page);
    });
  }

  function shell(pair, cell, who) {
    var wrap = document.createElement("span");
    wrap.className = "pair daf-shell";
    wrap.setAttribute("data-id", pair.getAttribute("data-id") || "");
    wrap.setAttribute("data-who", who);
    wrap.appendChild(cell);
    return wrap;
  }

  function layOut() {
    restore();
    if (!DESK.matches || typeof window.dafRenderer !== "function") {
      body.classList.remove("daf-laid");
      name();
      return;
    }
    var width = Math.min(main.clientWidth || 720, 760);
    amudim().forEach(function (amud) {
      var host = document.createElement("div");
      host.className = "daf-page";
      var after = amud.head || amud.lines[0];
      after.parentNode.insertBefore(host, amud.head ? after.nextSibling : after);
      // Shells for the commentaries, in order, each holding the real cell.
      var inner = [];
      var outer = [];
      amud.lines.forEach(function (pair) {
        [["rashi", inner], ["tosafot", outer]].forEach(function (pick) {
          var cell = companion(pair, pick[0]);
          if (!hasText(cell)) return;
          remember(cell);
          cell.hidden = false;
          pick[1].push(shell(pair, cell, pick[0]));
        });
      });
      function html(nodes) {
        return nodes
          .map(function (node) {
            return node.outerHTML;
          })
          .join(" ");
      }
      // The sizes and line heights are the ones the page draws (`daf.css` holds the
      // columns' lines to them): what the reader's own rules made of 17px and 12.5px,
      // 1.25 of the one under 1.85 and 0.9375 of the other under 1.95. Told 31px and
      // 21px while the lines stood 39px and 23px, its sums ran short by a line or more.
      var renderer = window.dafRenderer(host, {
        contentWidth: width + "px",
        mainWidth: "50%",
        padding: { vertical: "12px", horizontal: "20px" },
        fontFamily: { main: "var(--reading-hebrew)", inner: "var(--reading-hebrew)", outer: "var(--reading-hebrew)" },
        fontSize: { main: "21.25px", side: "11.75px" },
        lineHeight: { main: "39px", side: "23px" },
      });
      renderer.render(html(amud.lines), html(inner), html(outer), sideOf(amud));
      pin(host);
      // The strings it drew, swapped for the nodes they were made of.
      var drawn = renderer.containers;
      amud.lines.forEach(function (pair) {
        var copy = drawn.main.text.querySelector('.pair[data-id="' + pair.getAttribute("data-id") + '"]');
        if (!copy) return;
        remember(pair);
        copy.parentNode.replaceChild(pair, copy);
      });
      [["inner", inner], ["outer", outer]].forEach(function (pick) {
        var copies = drawn[pick[0]].text.querySelectorAll(".pair.daf-shell");
        pick[1].forEach(function (real, n) {
          if (copies[n]) copies[n].parentNode.replaceChild(real, copies[n]);
          var text = real.querySelector(".cmp-text");
          if (text && reader.drawBeside) reader.drawBeside(text);
        });
      });
      fit(host, drawn);
    });
    body.classList.add("daf-laid");
    name();
  }

  /* The renderer keeps its numbers in its stylesheet's one rule, shared by every amud on
   * the page, so the second amud laid out would move the first. Each page keeps its own,
   * on itself. */
  function pin(host) {
    var rule = null;
    Array.prototype.some.call(document.styleSheets, function (sheet) {
      try {
        var first = sheet.cssRules[0];
        if (first && host.classList.contains(String(first.selectorText).slice(1))) rule = first;
      } catch (error) {
        return false;
      }
      return !!rule;
    });
    if (!rule) return;
    for (var n = 0; n < rule.style.length; n++) {
      var name = rule.style[n];
      if (name.indexOf("--") === 0) host.style.setProperty(name, rule.style.getPropertyValue(name));
    }
  }

  /* The renderer works the columns' heights out from areas, and text breaks into whole
   * lines at whole words, so its sums can come out short: the Gemara's last lines run on
   * past a margin's spacer, into the comment that goes on across the page under it, or
   * one comment turns across the page while the other is still beside it. Measured here,
   * on the page as drawn (the real nodes, the real faces), and held: a margin the Gemara
   * still runs past is held down beside it to the Gemara's last line; where both comments
   * share the foot of the page half and half, the foot is held until the shorter ends;
   * and a comment that would turn across the page while the other still stands beside
   * it waits for the other to end. Holding one spacer moves the rest, so the page is
   * measured again, a few times at most. */
  function fit(host, drawn) {
    var main = drawn.main && drawn.main.text;
    if (!main) return;
    function bottom(node) {
      return node.getBoundingClientRect().bottom;
    }
    function hold(name, by) {
      var was = parseFloat(window.getComputedStyle(host).getPropertyValue(name)) || 0;
      host.style.setProperty(name, Math.ceil(was + by) + "px");
    }
    var sides = ["inner", "outer"];
    for (var round = 0; round < 12; round++) {
      var last = bottom(main);
      var held = false;
      var ends = {};
      var turns = {};
      var text = {};
      sides.forEach(function (side) {
        text[side] = bottom(drawn[side].text);
        turns[side] = bottom(drawn[side].spacers.mid);
        var end = drawn[side].spacers.end;
        ends[side] = end.offsetHeight > 0 ? bottom(end) : turns[side];
      });
      sides.forEach(function (side) {
        if (held || text[side] <= turns[side] + 1 || last <= turns[side] + 1) return;
        hold("--spacerHeights-" + side, last - turns[side]);
        held = true;
      });
      if (held) continue;
      var shared = ends.inner > turns.inner + 1 || ends.outer > turns.outer + 1;
      if (shared) {
        var edge = Math.max(ends.inner, ends.outer);
        var shorter = Math.min(text.inner, text.outer);
        if (shorter > edge + 1) {
          hold("--spacerHeights-end", shorter - edge);
          held = true;
        }
      } else {
        sides.forEach(function (side, n) {
          var other = sides[1 - n];
          if (held || text[side] <= turns[side] + 1) return;
          if (text[other] <= turns[side] + 1 || text[other] > turns[other] + 1) return;
          hold("--spacerHeights-" + side, text[other] - turns[side]);
          held = true;
        });
      }
      if (!held) break;
    }
    var tallest = 0;
    ["main", "inner", "outer"].forEach(function (column) {
      tallest = Math.max(tallest, drawn[column].el.offsetHeight);
    });
    host.style.height = tallest + "px";
  }

  // -- Steinsaltz on a line ----------------------------------------------------------

  var panel = document.createElement("aside");
  panel.className = "daf-explain";
  panel.hidden = true;
  panel.setAttribute("aria-live", "polite");
  panel.innerHTML =
    '<div class="daf-explain-top"><h2 class="daf-explain-title"></h2>' +
    '<button type="button" class="daf-close"></button></div><div class="daf-explain-body"></div>' +
    '<div class="daf-pager"><button type="button" data-step="-1"></button><button type="button" data-step="1"></button></div>';
  panel.querySelector(".daf-close").textContent = t("reader.daf.close", "Close");
  panel.querySelector('[data-step="-1"]').textContent = t("reader.daf.previous-line", "Previous line");
  panel.querySelector('[data-step="1"]').textContent = t("reader.daf.next-line", "Next line");
  document.body.appendChild(panel);
  var lent = []; // nodes lent to the panel, and where they live
  var explaining = null;

  function giveBack() {
    lent.forEach(function (home) {
      if (home.parent) home.parent.insertBefore(home.node, home.next);
    });
    lent = [];
    var holder = panel.querySelector(".daf-explain-body");
    holder.innerHTML = "";
    name();
  }
  function lend(node, into) {
    lent.push({ node: node, parent: node.parentNode, next: node.nextSibling });
    into.appendChild(node);
  }

  function explain(pair, relaid) {
    giveBack();
    lit("");
    if (!pair) {
      close();
      return;
    }
    explaining = pair;
    // Named by the line's address, 2a:6, the way a learner and Sefaria name it.
    panel.querySelector(".daf-explain-title").textContent = t("reader.daf.steinsaltz-on", "Steinsaltz on {n}").replace(
      "{n}",
      pair.id || ""
    );
    var holder = panel.querySelector(".daf-explain-body");
    // The explanation's words answer a tap like any other, so they stand in a shell
    // that carries the line's id.
    var wrap = document.createElement("div");
    wrap.className = "pair daf-shell";
    wrap.setAttribute("data-id", pair.getAttribute("data-id") || "");
    holder.appendChild(wrap);
    var hebrew = companion(pair, "steinsaltz");
    if (hebrew) {
      lend(hebrew, wrap);
      hebrew.hidden = false;
      var text = hebrew.querySelector(".cmp-text");
      if (text && reader.drawBeside) reader.drawBeside(text);
    }
    var english = pair.querySelector(".tr");
    if (english) lend(english, wrap);
    if (!DESK.matches) {
      ["rashi", "tosafot"].forEach(function (who) {
        var cell = companion(pair, who);
        if (!hasText(cell)) return;
        lend(cell, wrap);
        cell.hidden = false;
        var text = cell.querySelector(".cmp-text");
        if (text && reader.drawBeside) reader.drawBeside(text);
      });
    }
    panel.hidden = false;
    name();
    var opening = !body.classList.contains("daf-explaining");
    body.classList.add("daf-explaining");
    pair.classList.add("daf-lit");
    // The page has made room beside it: laid out again in the narrower width, once.
    if (opening && !relaid && DESK.matches) {
      giveBack();
      layOut();
      explaining = null;
      explain(pair, true);
    }
  }
  /* Opened by the reader's press, Steinsaltz is where the arrows go on from: his first
   * word next, then on through him (`reader-rest.js`, David, 2026-12-04). Not when the
   * page lays itself out again on a resize, which keeps the reader's place. */
  function open(pair) {
    explain(pair);
    var first = panel.hidden ? null : panel.querySelector(".cmp-text");
    if (first && reader.walkInto) reader.walkInto(first);
  }
  function close() {
    giveBack();
    panel.hidden = true;
    var wasOpen = body.classList.contains("daf-explaining");
    body.classList.remove("daf-explaining");
    if (explaining) explaining.classList.remove("daf-lit");
    explaining = null;
    if (wasOpen && DESK.matches) layOut();
  }
  panel.querySelector(".daf-close").addEventListener("click", close);
  Array.prototype.forEach.call(panel.querySelectorAll("[data-step]"), function (button) {
    button.addEventListener("click", function () {
      if (!explaining) return;
      var lines = pairs.filter(function (p) {
        return p.classList.contains("verse");
      });
      var at = lines.indexOf(explaining) + Number(button.getAttribute("data-step"));
      if (at >= 0 && at < lines.length) {
        explaining.classList.remove("daf-lit");
        open(lines[at]);
      }
    });
  });

  // -- a catchword lights the words it quotes ------------------------------------------

  function lit(id) {
    Array.prototype.forEach.call(document.querySelectorAll(".w.daf-quoted"), function (w) {
      w.classList.remove("daf-quoted");
    });
    return id;
  }
  /* The run of the line's words that a catchword spells: wherever its first word is met,
   * as many words on as keep matching, and the longest such run. A shortened catchword
   * (וכו׳) ends the run where it ends. */
  function quoted(pair, catchword) {
    var said = catchword
      .split(/\s+/)
      .map(letters)
      .filter(function (word) {
        return word && SHORTENED.indexOf(word) < 0;
      });
    if (!said.length) return [];
    var cell = pair.querySelector(".src:not([hidden])");
    var cells = pair.querySelectorAll(".src");
    for (var c = 0; c < cells.length; c++) {
      if (cells[c].offsetParent !== null) cell = cells[c];
    }
    if (!cell) return [];
    var words = Array.prototype.slice.call(cell.querySelectorAll(".w"));
    var spelled = words.map(function (w) {
      return letters(w.textContent);
    });
    var best = [];
    for (var at = 0; at < spelled.length; at++) {
      var run = 0;
      while (at + run < spelled.length && run < said.length && spelled[at + run] === said[run]) run++;
      if (run > best.length) best = words.slice(at, at + run);
    }
    return best;
  }
  /* The comment a tapped word stands in, and its catchword: Vilna's Rashi and Tosafot
   * open each comment with the words it explains, up to a dash, and a line's comments
   * are joined with a newline. Read off the cell's own text, so the catchword is
   * whatever the edition quoted. */
  function catchwordAt(cell, offset) {
    var text = cell.textContent || "";
    var from = text.lastIndexOf("\n", Math.max(0, offset - 1)) + 1;
    var to = text.indexOf("\n", offset);
    if (to < 0) to = text.length;
    var dash = text.indexOf(" \u2013 ", from);
    return dash >= 0 && dash < to ? text.slice(from, dash) : "";
  }
  document.addEventListener("click", function (event) {
    var target = event.target;
    if (!target || !target.closest) return;
    var word = target.closest(".cmp-text .w");
    var cell = word ? word.closest(".cmp-text") : null;
    var comment = cell ? cell.closest('.cmp[data-companion^="rashi"], .cmp[data-companion^="tosafot"]') : null;
    lit("");
    if (!comment) return;
    var holder = comment.closest(".pair");
    var id = holder ? holder.getAttribute("data-id") : "";
    var line = id ? main.querySelector('.pair.verse[data-id="' + id + '"]') : null;
    if (!line) return;
    var offset = Number((word.getAttribute("data-bare") || "0").split(",")[0]) || 0;
    var catchword = catchwordAt(cell, offset);
    if (!catchword) return;
    quoted(line, catchword).forEach(function (w) {
      w.classList.add("daf-quoted");
    });
  });

  // -- the line's number, and a phone's mark for its comments ---------------------------

  document.addEventListener(
    "click",
    function (event) {
      var number = event.target && event.target.closest ? event.target.closest(".pair.verse .verse-number") : null;
      if (!number) return;
      event.preventDefault();
      event.stopPropagation();
      var pair = number.closest(".pair");
      if (explaining === pair) close();
      else open(pair);
    },
    true
  );
  pairs.forEach(function (pair) {
    if (!pair.classList.contains("verse")) return;
    var count = ["rashi", "tosafot"].filter(function (who) {
      return hasText(companion(pair, who));
    }).length;
    if (!count) return;
    var mark = document.createElement("button");
    mark.type = "button";
    mark.className = "daf-mark";
    mark.textContent = t("reader.daf.comments", "Rashi and Tosafot");
    if (count === 1) {
      mark.textContent = hasText(companion(pair, "rashi"))
        ? t("reader.daf.rashi", "Rashi")
        : t("reader.daf.tosafot", "Tosafot");
    }
    mark.addEventListener("click", function () {
      open(pair);
    });
    pair.appendChild(mark);
  });
  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && explaining) close();
  });
  // `[` and `]` in the Keys card, on an amud built before they were (`talmud relay`
  // carries this file into it, and not the template).
  var keys = document.querySelector("#keys dl");
  if (keys && !keys.querySelector("dt.daf-columns-key")) {
    var named = document.createElement("dt");
    named.className = "daf-columns-key";
    named.textContent = "[ ]";
    var said = document.createElement("dd");
    said.textContent = t(
      "reader.daf.keys-columns",
      "the column before or after: the Gemara, Rashi, Tosafot; under a verse, its Onkelos and its Rashi"
    );
    var after = keys.querySelector("dd:nth-of-type(2)");
    keys.insertBefore(said, after ? after.nextSibling : null);
    keys.insertBefore(named, said);
  }

  // -- when ---------------------------------------------------------------------------

  var laying;
  function soon() {
    clearTimeout(laying);
    laying = setTimeout(function () {
      var open = explaining;
      if (open) close();
      layOut();
      if (open) explain(open);
    }, 120);
  }
  function start() {
    (document.fonts && document.fonts.ready ? document.fonts.ready : Promise.resolve()).then(layOut);
  }
  if (document.readyState === "complete") start();
  else window.addEventListener("load", start);
  window.addEventListener("resize", soon);
  if (DESK.addEventListener) DESK.addEventListener("change", soon);
  // The vowels change every word's width: the page is measured again.
  new MutationObserver(function (changes) {
    for (var n = 0; n < changes.length; n++) {
      var was = changes[n].oldValue || "";
      if (/\bnikkud\b/.test(was) !== body.classList.contains("nikkud")) {
        soon();
        return;
      }
    }
  }).observe(body, { attributes: true, attributeFilter: ["class"], attributeOldValue: true });
})();

/* The way through the Bavli (David, 2026-12-02), on an amud cut into the corpus and read
 * at /daf/<Tractate>/<amud>: the strip under the bar. Its links and its form work with no
 * script at all; this makes a choice go at once, checks a daf is in its tractate before
 * going, works out the Daf Yomi on the reader's own clock, and turns the amud on
 * Shift with ← or →, in the text's direction: in Hebrew the next amud is to the left.
 * Plain ← and → stay the reader's own, a word at a time.
 */
(function () {
  "use strict";
  var nav = document.getElementById("daf-nav");
  var held = document.getElementById("daf-nav-data");
  if (!nav || !held) return;
  var data;
  try {
    data = JSON.parse(held.textContent || "{}");
  } catch (error) {
    return;
  }
  function t(key, english, fill) {
    var said = window.TargumStrings;
    if (said && said.t) return said.t(key, english, fill);
    return english.replace(/\{(\w+)\}/g, function (all, name) {
      return fill && Object.prototype.hasOwnProperty.call(fill, name) ? String(fill[name]) : all;
    });
  }
  // A page served with a key keeps it on every address it goes to, as the bar's do.
  function keyed(href) {
    var key = /[?&]k=([^&#]+)/.exec(window.location.search);
    return key ? href + (href.indexOf("?") < 0 ? "?" : "&") + "k=" + key[1] : href;
  }
  function index(amud) {
    var found = /^(\d+)([ab])$/.exec(String(amud || ""));
    return found ? Number(found[1]) * 2 - 1 + (found[2] === "b" ? 1 : 0) : -1;
  }
  function address(slug, amud) {
    return "/daf/" + encodeURIComponent(slug) + "/" + amud;
  }
  var tractates = data.tractates || [];
  function bySlug(slug) {
    for (var n = 0; n < tractates.length; n++) if (tractates[n].slug === slug) return tractates[n];
    return null;
  }
  function byName(name) {
    for (var n = 0; n < tractates.length; n++) if (tractates[n].name === name) return tractates[n];
    return null;
  }
  function holds(one, amud) {
    var at = index(amud);
    return !!one && at >= index(one.first) && at <= index(one.last);
  }
  function go(href) {
    window.location.href = keyed(href);
  }

  // -- the Daf Yomi ------------------------------------------------------------------
  // The cycle is 2,711 days, and the fifteenth began on 2020-01-05 at Berakhot 2 (the
  // same arithmetic as `talmud.shas.daf_yomi`, which the tests hold to Hebcal's dates).
  var START = Date.UTC(2020, 0, 5);
  var DAY = 86400000;
  function dafYomi(day) {
    var rows = data.yomi || [];
    var total = 0;
    rows.forEach(function (row) {
      total += row[2] - row[1] + 1;
    });
    if (!total) return null;
    var left = Math.floor((day - START) / DAY) % total;
    if (left < 0) left += total;
    for (var n = 0; n < rows.length; n++) {
      var span = rows[n][2] - rows[n][1] + 1;
      if (left < span) return [rows[n][0], rows[n][1] + left];
      left -= span;
    }
    return null;
  }
  // Where a daf of the cycle opens here: its first side, or its second where the
  // tractate starts there (Tamid 25b); a daf with no Gemara (Shekalim, Kinnim, Middot)
  // opens the first tractate after it that has one.
  function opens(name, daf) {
    var held = byName(name);
    if (held) {
      if (holds(held, daf + "a")) return [held, daf + "a"];
      if (holds(held, daf + "b")) return [held, daf + "b"];
    }
    var rows = data.yomi || [];
    var at = -1;
    for (var n = 0; n < rows.length; n++) if (rows[n][0] === name) at = n;
    for (var step = 1; step <= rows.length; step++) {
      var onward = byName(rows[(at + step) % rows.length][0]);
      if (onward) return [onward, onward.first];
    }
    return null;
  }
  window.targumDafYomi = { dafYomi: dafYomi, opens: opens };
  var yomi = document.getElementById("daf-yomi");
  if (yomi) {
    var now = new Date();
    var today = dafYomi(Date.UTC(now.getFullYear(), now.getMonth(), now.getDate()));
    var target = today && opens(today[0], today[1]);
    if (target) {
      yomi.href = keyed(address(target[0].slug, target[1]));
      var name = today[0] + " " + today[1];
      var here = byName(today[0]);
      yomi.title = here
        ? t("reader.daf.yomi-today", "Today's daf: {name}", { name: name })
        : t("reader.daf.yomi-elsewhere", "Today's daf is {name}, which has no Gemara. This opens {opens}.", {
            name: name,
            opens: target[0].name + " " + target[1],
          });
      if (target[0].slug === data.slug && target[1] === data.amud) yomi.setAttribute("aria-current", "page");
    }
  }

  // -- the arrows, and the keys ------------------------------------------------------
  Array.prototype.forEach.call(nav.querySelectorAll("a.daf-step[href]"), function (link) {
    link.href = keyed(link.getAttribute("href"));
  });
  window.addEventListener(
    "keydown",
    function (event) {
      if (!event.shiftKey || event.metaKey || event.ctrlKey || event.altKey) return;
      if (event.key !== "ArrowLeft" && event.key !== "ArrowRight") return;
      if (/^(INPUT|SELECT|TEXTAREA)$/.test((event.target && event.target.tagName) || "")) return;
      var rtl = window.getComputedStyle(nav).direction === "rtl";
      var onward = (event.key === "ArrowLeft") === rtl;
      var to = onward ? data.next : data.prev;
      if (!to) return;
      event.preventDefault();
      event.stopImmediatePropagation();
      go(to.href);
    },
    true
  );

  // -- the tractate, the daf and its side --------------------------------------------
  var form = document.getElementById("daf-go");
  if (!form) return;
  var select = form.querySelector(".daf-tractate");
  var number = form.querySelector(".daf-number");
  var side = form.querySelector('input[name="side"]');
  var said = document.getElementById("daf-said");
  function say(text) {
    if (said) said.textContent = text;
  }
  function wanted() {
    var daf = String(number.value || "").replace(/[^0-9]/g, "");
    return daf ? daf + (side.value === "b" ? "b" : "a") : "";
  }
  function open() {
    var one = bySlug(select.value);
    var amud = wanted();
    if (!one) return;
    if (!holds(one, amud)) {
      say(t("reader.daf.not-in", "{tractate} runs from {first} to {last}.", {
        tractate: one.name,
        first: one.first,
        last: one.last,
      }));
      number.focus();
      return;
    }
    go(address(one.slug, amud));
  }
  form.addEventListener("submit", function (event) {
    event.preventDefault();
    open();
  });
  // A tractate chosen opens at its start, as a book opens at its first page.
  select.addEventListener("change", function () {
    var one = bySlug(select.value);
    if (one) go(address(one.slug, one.first));
  });
  Array.prototype.forEach.call(form.querySelectorAll(".daf-side [data-side]"), function (button) {
    button.addEventListener("click", function () {
      side.value = button.getAttribute("data-side");
      Array.prototype.forEach.call(form.querySelectorAll(".daf-side [data-side]"), function (other) {
        other.setAttribute("aria-pressed", other === button ? "true" : "false");
      });
      open();
    });
  });
})();
