/* The daf (targum-internal#775; design.md §12, 2026-12-01). The reader is the same reader:
 * every word is drawn by reader.js and answers its tap there, and is saved to its list
 * there. This only moves the page's own nodes into the shape Vilna printed.
 *
 * On a desk each amud is laid out by daf-renderer (vendored, MIT): the Gemara down the
 * centre, Rashi in the inner margin and Tosafot in the outer, flowing as printed. The
 * renderer measures HTML strings; once it has, the strings it drew are swapped for the
 * real nodes, which are the same text, so the measure holds. A comment taken out of its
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
      var renderer = window.dafRenderer(host, {
        contentWidth: width + "px",
        mainWidth: "50%",
        padding: { vertical: "12px", horizontal: "20px" },
        fontFamily: { main: "var(--reading-hebrew)", inner: "var(--reading-hebrew)", outer: "var(--reading-hebrew)" },
        fontSize: { main: "17px", side: "12.5px" },
        lineHeight: { main: "31px", side: "21px" },
      });
      renderer.render(html(amud.lines), html(inner), html(outer), sideOf(amud));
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
    });
    body.classList.add("daf-laid");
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
        explain(lines[at]);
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
      else explain(pair);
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
      explain(pair);
    });
    pair.appendChild(mark);
  });
  document.addEventListener("keydown", function (event) {
    if (event.key === "Escape" && explaining) close();
  });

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
