/* Where a write goes, for every page targum serves.
 *
 * `durable.js` defines these first and better, but it is only inlined into a reader —
 * the one artefact that gets opened from disk, where `localStorage` does not reliably
 * keep what it is given (targum-internal#137). Every other page is served over HTTP,
 * where a write keeps and the plain call is the whole of it.
 *
 * This file is in the <head> of every template that keeps anything, so defining the
 * fallback here covers every page, and `||` means the reader's durable version is never displaced.
 *
 * It was `theme.js` until 2026-09-19, and chose between light and dark as well. There is
 * one look now (design.md §12), and this is what was left.
 */
/* When the store is full (targum-internal#788). A browser keeps about 5 million
 * characters a site in `localStorage`, and a reader with a long word list in two
 * languages reaches it: measured on 2026-12-28 at 10 MB, three quarters of it that
 * reader's own words and meanings. From there every write was refused, and refused in
 * silence, so a page went on reading what it held before: a finish that never showed,
 * thirty words marked and unmarked by a reload, and the sync carrying the old copy back
 * over the good one IndexedDB had kept.
 *
 * So a refused write first makes room by dropping what is only a copy of what the
 * server says (the library's last answer, redrawn by the next), and tries again. A
 * write that is still refused is held for the page, and every read of that name on this
 * page is answered from it, so the page never contradicts itself and nothing is written
 * back from the copy it replaced. On a reader the write has gone to IndexedDB as well
 * (`durable.js`), which is the copy the next opening believes. The first refusal on a
 * page is reported (`report.js`), so it is counted rather than met by a reader. */
(function () {
  if (window.targumPut) return;
  var CACHE = "targum:library-last";
  var held = Object.create(null);
  var told = false;

  function full(error) {
    return !!error && (error.name === "QuotaExceededError" || error.code === 22);
  }
  try {
    var get = Storage.prototype.getItem;
    var drop = Storage.prototype.removeItem;
    Storage.prototype.getItem = function (name) {
      if (name in held && this === localStorage) return held[name];
      return get.call(this, name);
    };
    Storage.prototype.removeItem = function (name) {
      if (name in held && this === localStorage) delete held[name];
      return drop.call(this, name);
    };
  } catch (e) {}

  function put(name, value) {
    localStorage.setItem(name, value);
    delete held[name];
    return true;
  }
  window.targumPut = function (name, value) {
    try {
      return put(name, value);
    } catch (error) {
      if (!full(error)) return false;
    }
    try {
      if (name !== CACHE) localStorage.removeItem(CACHE);
      return put(name, value);
    } catch (error) {}
    held[name] = String(value);
    if (!told && window.TargumReport) {
      told = true;
      window.TargumReport.report("Storage full: " + name, "");
    }
    return false;
  };
})();

window.targumKeep =
  window.targumKeep ||
  function (name, value) {
    window.targumPut(name, value);
  };
window.targumForget =
  window.targumForget ||
  function (name) {
    try {
      localStorage.removeItem(name);
    } catch (error) {}
  };

/* Who is signed in, asked once for the whole page (targum-internal#484).
 *
 * Every desk page has four or five scripts that want `/account/me` — the inbox, the
 * language keys, the account's corner, the page's own script — and each asked for itself,
 * so a cold load sent the same question three to five times, some of them waiting on each
 * other, at 150 ms a round trip on a phone. Here, the first to ask sends it and the rest are
 * handed a copy of the same answer. A copy because a response can be read only once.
 *
 * `fresh` asks again and keeps the new answer: what `sync.js` does after the reader has
 * changed something the answer carries, their languages. A request that fails, or is
 * answered with anything but a 2xx, is forgotten once its callers have it, so the next to
 * ask tries again rather than inheriting the failure: after a 502, the connection coming
 * back (`TargumSync.flush`) has to reach the account.
 */
window.targumMe =
  window.targumMe ||
  (function () {
    var asked = null;
    return function (address, options, fresh) {
      if (!asked || fresh) {
        var going = fetch(address, options);
        asked = going;
        going.then(
          function (response) {
            if (!response.ok && asked === going) asked = null;
          },
          function () {
            if (asked === going) asked = null;
          }
        );
      }
      return asked.then(function (response) {
        return response.clone();
      });
    };
  })();
