/* The Tanakh map (targum-internal#144; design.md §12, 2026-09-28).
 *
 * The page arrives with every chapter already drawn as a square and linked to where it is
 * read; this shades them. `/tanakh-map.json` says, for whoever is signed in, the whole
 * percentage of each chapter's running words they have marked known, and which chapters
 * this week's portion covers. A chapter it says nothing about is not measured — Aramaic,
 * or not a chapter of Hebrew at all — and keeps its own look rather than reading as 0%.
 *
 * The ramp's turns are the page's `data-steps`, written from `coverage.MAP_STEPS`, so the
 * square, the legend and the server count one way.
 *
 * A chapter read through wears a check; one read in part, a dot, and its card says how
 * many verses (design.md §12, "A portion's aliyot are ticked where they are read",
 * 2026-12-02): one aliyah is seldom a whole chapter. The year's ticks fill by the share
 * of each portion's aliyot finished.
 *
 * The card says what a square is on hover and on focus. On a phone a square is seven
 * pixels, a thing to point at rather than to press, so a tap there shows the card and
 * the card's Read is the press; with a mouse the square itself is the link.
 *
 * The squares are one stop for the keyboard, not 929: Tab lands on the map, and the
 * arrows walk it — across a chapter at a time, up and down a row of ten, which is how
 * each book's squares are laid out.
 */
(function () {
  "use strict";

  var map = document.getElementById("tanakh-map");
  var legend = document.getElementById("tanakh-legend");
  var card = document.getElementById("tanakh-card");
  if (!map || !legend || !card) return;

  var strings = window.TargumStrings;
  function t(key, english, fill) {
    return strings ? strings.t(key, english, fill) : english;
  }
  function tn(key, count, one, other, fill) {
    return strings ? strings.tn(key, count, one, other, fill) : (count === 1 ? one : other).replace("{n}", count);
  }

  var key = window.TARGUM_KEY || "";
  function keyed(path) {
    if (!key) return path;
    var hash = path.indexOf("#");
    var bare = hash < 0 ? path : path.slice(0, hash);
    var tail = hash < 0 ? "" : path.slice(hash);
    return bare + (bare.indexOf("?") < 0 ? "?" : "&") + "k=" + encodeURIComponent(key) + tail;
  }

  var turns = (legend.getAttribute("data-steps") || "")
    .split(" ")
    .filter(Boolean)
    .map(Number);
  function step(percent) {
    var on = 0;
    for (var i = 0; i < turns.length; i++) if (percent >= turns[i]) on = i + 1;
    return on;
  }

  // What the sentence over the map counts: a chapter read with a word to look up now
  // and then rather than one a line.
  var NINE_IN_TEN = 90;

  var cells = Array.prototype.slice.call(map.querySelectorAll(".cell"));
  var shares = {};
  var week = {};
  var finished = {};
  var partly = {};
  var portions = {};
  var signedIn = false;

  cells.forEach(function (cell, at) {
    if (cell.tagName === "A") cell.setAttribute("href", keyed(cell.getAttribute("href")));
    cell.setAttribute("tabindex", at === 0 ? "0" : "-1");
  });

  function shade() {
    var within = 0;
    var measured = 0;
    cells.forEach(function (cell) {
      var ref = cell.getAttribute("data-ref");
      var percent = shares[ref];
      var away = cell.classList.contains("away");
      if (typeof percent === "number" && !away) {
        cell.setAttribute("data-step", String(step(percent)));
        measured += 1;
        if (percent >= NINE_IN_TEN) within += 1;
      } else {
        cell.removeAttribute("data-step");
      }
      cell.classList.toggle("week", !!week[ref]);
      // Read through: a check over the square's own step (#144; §12, 2026-10-08).
      cell.classList.toggle("read", !!finished[ref] && !away);
      // Read in part: a dot, never over the check (§12, 2026-12-02).
      cell.classList.toggle("part", !finished[ref] && !!partly[ref] && !away);
    });
    var sum = document.getElementById("tanakh-sum");
    if (!sum) return;
    if (!signedIn) {
      sum.textContent = t("tanakh.sum.signed-out", "Sign in, and the squares show how much of each chapter you'd understand.");
      return;
    }
    sum.textContent = measured
      ? tn(
          "tanakh.sum.within",
          within,
          "{n} chapter where you know 90% of the words or more.",
          "{n} chapters where you know 90% of the words or more."
        )
      : "";
  }

  function tell(cell) {
    var ref = cell.getAttribute("data-ref") || "";
    var verses = Number(cell.getAttribute("data-verses") || 0);
    var portion = cell.getAttribute("data-portion") || "";
    var aramaic = cell.classList.contains("aramaic");
    var away = cell.classList.contains("away");
    var percent = shares[ref];

    document.getElementById("card-title").textContent = ref;
    var meta = [tn("tanakh.card.verses", verses, "{n} verse", "{n} verses")];
    if (portion) meta.push(portion);
    if (week[ref]) meta.push(t("tanakh.card.this-week", "This week's portion"));
    if (finished[ref]) meta.push(t("tanakh.card.finished", "You've read it"));
    else if (partly[ref] && !away)
      meta.push(tn("tanakh.card.partly", partly[ref], "You've read {n} verse of it", "You've read {n} verses of it"));
    document.getElementById("card-meta").textContent = meta.join(" · ");

    var said = "";
    if (away) said = t("tanakh.card.away", "Not in the library yet.");
    else if (aramaic) said = t("tanakh.card.aramaic", "Aramaic. We don't measure it against your Hebrew words yet.");
    else if (typeof percent === "number")
      said = t("tanakh.card.share", "You know {share}% of its words.", { share: percent });
    document.getElementById("card-share").textContent = said;

    var read = document.getElementById("card-read");
    read.hidden = away || cell.tagName !== "A";
    if (!read.hidden) {
      read.setAttribute("href", cell.getAttribute("href"));
      read.setAttribute("aria-label", t("tanakh.card.read", "Read {ref}", { ref: ref }));
    }
    card.hidden = false;
  }

  function cellOf(target) {
    return target && target.classList && target.classList.contains("cell") && map.contains(target) ? target : null;
  }

  map.addEventListener("mouseover", function (event) {
    var cell = cellOf(event.target);
    if (cell) tell(cell);
  });
  map.addEventListener("focusin", function (event) {
    var cell = cellOf(event.target);
    if (cell) tell(cell);
  });

  var coarse = window.matchMedia && window.matchMedia("(hover: none) and (pointer: coarse)");
  map.addEventListener("click", function (event) {
    var cell = cellOf(event.target);
    if (!cell) return;
    if (cell.tagName !== "A" || (coarse && coarse.matches)) {
      event.preventDefault();
      tell(cell);
    }
  });

  map.addEventListener("keydown", function (event) {
    var cell = cellOf(event.target);
    if (!cell) return;
    var at = cells.indexOf(cell);
    var to = {
      ArrowRight: at + 1,
      ArrowLeft: at - 1,
      ArrowDown: at + 10,
      ArrowUp: at - 10,
      Home: 0,
      End: cells.length - 1,
    }[event.key];
    if (to === undefined) return;
    event.preventDefault();
    to = Math.max(0, Math.min(cells.length - 1, to));
    cell.setAttribute("tabindex", "-1");
    cells[to].setAttribute("tabindex", "0");
    cells[to].focus();
  });

  /* The year of portions (#144). A tick is as wide as the chapters it is read from, set
   * here because the page's styles are pinned and an inline width would be refused.
   * Hover or focus on a tick lights its chapters; on a Torah chapter, its tick. */
  var year = document.getElementById("tanakh-year");
  var yearSaid = document.getElementById("year-said");
  var ticks = year ? [].slice.call(year.querySelectorAll(".year-tick")) : [];
  var cellAt = {};
  cells.forEach(function (cell) {
    cellAt[cell.getAttribute("data-ref")] = cell;
  });
  // A chapter's tick is the first portion that holds it: the one its first verse is read
  // in, since a portion that shares a chapter starts partway through it.
  var tickFor = {};
  ticks.forEach(function (tick) {
    tick.setAttribute("data-label", tick.getAttribute("aria-label") || "");
    var chapters = (tick.getAttribute("data-chapters") || "").split("|");
    tick.parentNode.style.flexGrow = String(chapters.length);
    tick.setAttribute("href", keyed(tick.getAttribute("href")));
    chapters.forEach(function (ref) {
      if (!tickFor[ref]) tickFor[ref] = tick;
    });
  });
  var lit = null;
  // This week's tick, once `/tanakh-map.json` names it: the line at the strip's far end
  // says it whenever no other tick is pointed at (board LibraryTanakh).
  var thisWeek = null;

  /* "This week: Noach · Genesis 6–11", or a pointed tick's own "Lech Lecha · Genesis
     12–17". The name in its own element, so it can be ink in a quieter line. */
  function sayTick(tick) {
    if (!yearSaid) return;
    yearSaid.textContent = "";
    if (!tick) return;
    if (tick === thisWeek) {
      yearSaid.appendChild(document.createTextNode((yearSaid.getAttribute("data-this-week") || "") + " "));
    }
    var name = document.createElement("strong");
    name.textContent = tick.getAttribute("data-name") || "";
    yearSaid.appendChild(name);
    var span = tick.getAttribute("data-span") || "";
    if (span) yearSaid.appendChild(document.createTextNode(" · " + span));
    var done = readOf(tick);
    if (done) yearSaid.appendChild(document.createTextNode(" · " + done));
  }

  /* "3 of 7 aliyot read", for a portion with any finished; "" for one with none. */
  function readOf(tick) {
    var counted = portions[tick.getAttribute("data-slug")];
    if (!counted || !counted[0]) return "";
    return tn("tanakh.year.read", counted[1], "{read} of {n} aliyah read", "{read} of {n} aliyot read", {
      read: counted[0],
    });
  }

  /* Each tick filled by the share of its aliyot finished, from the start of the tick, in
     leaf (§4: progress). Signed out the answer names none, and nothing is filled. */
  function fill() {
    ticks.forEach(function (tick) {
      var counted = portions[tick.getAttribute("data-slug")];
      var share = counted && counted[1] ? Math.min(1, counted[0] / counted[1]) : 0;
      tick.classList.toggle("some", share > 0);
      if (share > 0) tick.style.setProperty("--read", String(share));
      else tick.style.removeProperty("--read");
      var done = readOf(tick);
      var label = tick.getAttribute("data-label") || "";
      tick.setAttribute("aria-label", done ? label + ", " + done : label);
    });
  }

  function light(tick) {
    if (lit === tick) return;
    if (lit) {
      lit.classList.remove("lit");
      (lit.getAttribute("data-chapters") || "").split("|").forEach(function (ref) {
        if (cellAt[ref]) cellAt[ref].classList.remove("lit");
      });
    }
    lit = tick;
    sayTick(tick || thisWeek);
    if (!tick) return;
    tick.classList.add("lit");
    (tick.getAttribute("data-chapters") || "").split("|").forEach(function (ref) {
      if (cellAt[ref]) cellAt[ref].classList.add("lit");
    });
  }

  function tickOf(target) {
    return target && target.classList && target.classList.contains("year-tick") ? target : null;
  }

  if (year) {
    year.addEventListener("mouseover", function (event) {
      var tick = tickOf(event.target);
      if (tick) light(tick);
    });
    year.addEventListener("focusin", function (event) {
      var tick = tickOf(event.target);
      if (tick) light(tick);
    });
    year.addEventListener("mouseleave", function () {
      light(null);
    });
    year.addEventListener("focusout", function () {
      light(null);
    });
    ["mouseover", "focusin"].forEach(function (kind) {
      map.addEventListener(kind, function (event) {
        var cell = cellOf(event.target);
        if (cell) light(tickFor[cell.getAttribute("data-ref")] || null);
      });
    });
    map.addEventListener("mouseleave", function () {
      light(null);
    });
  }

  shade();
  if (typeof fetch !== "function") return;
  fetch(keyed("/tanakh-map.json"), { credentials: "same-origin" })
    .then(function (answer) {
      return answer.json();
    })
    .then(function (said) {
      if (!said) return;
      signedIn = !!said.signedIn;
      shares = said.chapters || {};
      week = {};
      finished = {};
      (said.finished || []).forEach(function (ref) {
        finished[ref] = true;
      });
      partly = said.partly || {};
      portions = said.portions || {};
      (said.week || []).forEach(function (ref) {
        week[ref] = true;
      });
      thisWeek = null;
      ticks.forEach(function (tick) {
        var now = !!said.portion && tick.getAttribute("data-slug") === said.portion;
        tick.classList.toggle("week", now);
        if (now) thisWeek = tick;
      });
      fill();
      if (!lit) sayTick(thisWeek);
      shade();
    })
    .catch(function () {
      /* nothing to shade with is the map as drawn: every chapter, unshaded */
    });
})();
