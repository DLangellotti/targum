/* Keeping the browser's word list and the account's word list the same thing.
 *
 * The stores themselves do not move. Every page still reads and writes
 * `targum:vocab:<language>`, `targum:picked:<document>` and `targum:docs` exactly as
 * it did when there were no accounts, because that is what makes the signed-out case
 * keep working and what made this possible to add without rewriting three pages. This
 * file sits underneath: on load it takes whatever the account has that the browser
 * lacks, and after any change it hands back whatever the browser has that the account
 * lacks.
 *
 * Two decisions worth knowing about.
 *
 * **Pull on load, push during.** A pull that arrived mid-session would have to reconcile
 * with a page that has already read its store into memory and drawn from it. Instead the
 * pull happens once, on load, and a page that is told something changed re-reads and
 * redraws itself. Anything a second device does shows up the next time a page is opened,
 * which for a reading app is soon enough and is worth what it saves.
 *
 * **Deletes are remembered separately.** Taking a word off the list removes it from its
 * store, and a store cannot say why something is absent. `targum:gone` holds the fact
 * that a removal happened and when, which is the difference between "I deleted this"
 * and "I have not heard of this yet" — and without it every delete comes back on the
 * next sync from the other device.
 *
 * One thing the account holds that the browser never does: a conversation. The chat's
 * turns are the server's, because the same conversation has to be resumable from a
 * client that is not this browser, and because a chat is not a reader. Reading
 * position, words and days stay here; see `chat/session.py`.
 */

(function () {
  "use strict";

  var STATE = "targum:sync"; // { email, revision, pushed, mended }
  var GONE = "targum:gone"; // { "w:he:lemma": seen, "p:<id>": seen }
  var VOCAB = "targum:vocab:";
  var PICKED = "targum:picked:";
  var DOCS = "targum:docs";
  var OPENED = "targum:opened";
  var DAYS = "targum:days"; // { "2026-08-25": 1 } — a set, written by the reader
  /* Which languages the account says it reads, mirrored here so a page can ask without
     waiting for a round trip.
   *
   * A page draws before the account answers, and the pages that show definitions cannot
   * afford to be generous in the meantime: being briefly wrong here means printing a
   * column of meanings in a language somebody does not read. The account stays the
   * authority — this is rewritten on every start — and being one page load stale is the
   * price of never showing the wrong language for a frame.
   *
   * Absent means nobody has ever signed in on this browser, which is not the same as
   * "reads nothing": signed out, on a machine somebody runs themselves, everything they
   * have is theirs and nothing is hidden. `clearLocal` sweeps this with the rest. */
  var READS = "targum:reads";
  // And which it says are being learned, for the same reason and read by `lang.js`: the
  // switcher on the reading pages is drawn before the account answers.
  var LEARNING = "targum:learning";
  // And the learned languages whose meanings it asked for in the language itself
  // (targum-internal#538), for the reader's card and Your Words on the first frame.
  var ITSELF = "targum:meanings-in-itself";

  /* The account's whole record is asked for once more, whatever this browser last had,
   * where `mended` is under this. The daf's pages of 2026-12-01 to 12-03 took Hebrew words
   * off this browser's Hebrew list on every word marked on an amud, every word of its
   * Rashi, Tosafot and Steinsaltz, and with no tombstone: the account kept them, and a
   * pull asks only for what changed since, so they never came back (David, 2026-12-04,
   * "lots of words I know highlighted" in Steinsaltz). A row is taken only where this
   * browser holds nothing newer and buried nothing, as on every pull. Raise it to ask
   * again for another such repair.
   *
   * 2: the daf's marks filed again by the clause they were read in, on the box, by
   * `targum talmud refile` (targum-internal#779). Its tombstones and new rows carry a
   * new revision anyway; asked again so a browser that missed a pull takes them whole. */
  var MENDED = 2;

  // A tombstone is a few bytes and a delete is rare, but a browser that has been in use
  // for years should not carry every word it ever unmarked. Anything this old has long
  // since reached every device that was going to see it.
  var TOMBSTONE_DAYS = 120;

  // The chrome pages are handed the key in a variable; a reader carries it in its own
  // address, because a reader is also a file you can open straight off the disk.
  var key =
    window.TARGUM_KEY || new URLSearchParams(location.search).get("k") || "";
  var listeners = [];
  var pending = null;
  var busy = false;
  var again = false;

  /* --- the browser's own store ---------------------------------------------- */

  function read(name, fallback) {
    try {
      return JSON.parse(localStorage.getItem(name) || fallback) || JSON.parse(fallback);
    } catch (e) {
      return JSON.parse(fallback);
    }
  }

  // A key kept as a bare string rather than JSON: the language.
  function local(name) {
    try {
      return localStorage.getItem(name) || "";
    } catch (e) {
      return "";
    }
  }

  function write(name, value) {
    try {
      targumKeep(name, JSON.stringify(value));
    } catch (e) {}
  }

  function drop(name) {
    try {
      targumForget(name);
    } catch (e) {}
  }

  function names(prefix) {
    var found = [];
    try {
      for (var i = 0; i < localStorage.length; i++) {
        var name = localStorage.key(i);
        if (name && name.indexOf(prefix) === 0) found.push(name);
      }
    } catch (e) {}
    return found;
  }

  function state() {
    return read(STATE, "{}");
  }

  // `seen` is when the reader last touched a record. Older records predate the field
  // and only have `at`, which is when it was first kept — near enough, and it is what
  // makes everything already in a browser get claimed on the first sync.
  function touchedAt(record) {
    return Number(record.seen || record.at || 0) || 0;
  }

  // The reader's own local day, as `reader.js` writes it. Two copies of one rule, which
  // is what separate IIFEs cost — but they have to agree: if this one said UTC, the day
  // the reader just wrote would not match the day this filters for, and it would sit in
  // the browser unpushed until the next full exchange.
  function today() {
    var now = new Date();
    return (
      now.getFullYear() +
      "-" +
      String(now.getMonth() + 1).padStart(2, "0") +
      "-" +
      String(now.getDate()).padStart(2, "0")
    );
  }

  /* --- what this browser has, in the shape the account speaks --------------- */

  function localWords(since) {
    var out = [];
    names(VOCAB).forEach(function (name) {
      var language = name.slice(VOCAB.length);
      var store = read(name, "{}");
      Object.keys(store).forEach(function (lemma) {
        var word = store[lemma] || {};
        if (touchedAt(word) <= since) return;
        // No `meaning` and no `note`. What a word means is a fact about a language pair
        // and lives in `targum:meanings:<source>:<target>`; the word record is what is
        // true about the word whichever language you read it in. The columns are still
        // on the account, holding what was written before the two were told apart, and
        // the merge keeps a field a push does not mention — which is what stops this
        // from erasing them on the way past.
        out.push({
          language: language,
          lemma: lemma,
          surface: word.surface || "",
          status: word.status === undefined ? null : word.status,
          band: word.band || "",
          learned: word.learned ? 1 : 0,
          // A say-so word met again and not looked up (design.md §12, 2026-12-14).
          confirmed: word.confirmed ? 1 : 0,
          // How the word got here: "claimed" for one ticked off on "Words you may
          // already know", "" for one met in a text (targum-internal#245).
          source: word.source || "",
          at: word.at || 0,
          // Known by ear (targum-internal#536): the reader's press, and only that. Sent
          // on every record this page pushes; a page from before it sends nothing, and
          // the account keeps what it has.
          ear: word.ear ? 1 : 0,
          // What the word came with in its line (targum-internal#782). The account keeps
          // the first one, so a page that sends "" never takes it away.
          frame: word.frame || "",
          seen: touchedAt(word),
        });
      });
    });
    return out;
  }

  /* What words and phrases mean, per language pair.
   *
   * `targum:meanings:<source>:<target>` on this side, one row per (source, target, term)
   * on the account's. Kept apart from the word for the reason the table's own comment
   * gives: the word is the same word whichever language you read it in, and the meaning
   * is not — one slot for both let a Russian reading overwrite an English one under a
   * merge that had no way of telling they were about different things.
   */
  var MEANINGS = "targum:meanings:";

  function localMeanings(since) {
    var out = [];
    names(MEANINGS).forEach(function (name) {
      var pair = name.slice(MEANINGS.length).split(":");
      if (pair.length !== 2 || !pair[0] || !pair[1]) return;
      var store = read(name, "{}");
      Object.keys(store).forEach(function (term) {
        var record = store[term] || {};
        if (touchedAt(record) <= since) return;
        out.push({
          source: pair[0],
          target: pair[1],
          term: term,
          meaning: record.meaning || "",
          note: record.note || "",
          at: record.at || 0,
          seen: touchedAt(record),
        });
      });
    });
    return out;
  }

  function localPhrases(since) {
    var out = [];
    names(PICKED).forEach(function (name) {
      var document_ = name.slice(PICKED.length);
      var store = read(name, "{}");
      var changed = false;
      Object.keys(store).forEach(function (segment) {
        (store[segment] || []).forEach(function (pick) {
          // A phrase's place in an array is not a name for it: deleting the first
          // phrase in a sentence renames every phrase after it. One is minted here,
          // the first time a phrase is looked at, and never changes again.
          if (!pick.id) {
            pick.id = "p" + (pick.at || Date.now()) + "-" + Math.random().toString(36).slice(2, 8);
            changed = true;
          }
          if (touchedAt(pick) <= since) return;
          // The span is the phrase and belongs to the source sentence; what it reads as
          // belongs to a language pair and travels with the meanings. See `localWords`.
          out.push({
            id: pick.id,
            document: document_,
            segment: segment,
            span_start: pick.start || 0,
            span_end: pick.end || 0,
            text: pick.text || "",
            status: pick.status === undefined ? null : pick.status,
            at: pick.at || 0,
            seen: touchedAt(pick),
          });
        });
      });
      if (changed) write(name, store);
    });
    return out;
  }

  function localDocs(since) {
    var docs = read(DOCS, "{}");
    var opened = read(OPENED, "{}");
    var out = [];
    var hashes = {};
    Object.keys(docs).forEach(function (hash) {
      hashes[hash] = true;
    });
    Object.keys(opened).forEach(function (hash) {
      hashes[hash] = true;
    });
    Object.keys(hashes).forEach(function (hash) {
      var doc = docs[hash] || {};
      var when = Math.max(Number(doc.updated || 0), Number(opened[hash] || 0));
      if (when <= since) return;
      out.push({
        hash: hash,
        title: doc.title || "",
        language: doc.language || "",
        updated: doc.updated || 0,
        opened: opened[hash] || 0,
        done: doc.done || 0,
        seen: when,
      });
    });
    return out;
  }

  /* Which parts of which texts have been finished. They live inside the document's own
     record — `record.sections`, a map of section number to when — and travel as one row
     each, because that is the only shape the merge cannot lose: see the `section` table
     in accounts.py for why a map in a column would take a morning's reading with it.

     A section un-finished is a tombstone under `s:<hash>:<section>`, gathered above with
     the dropped words and phrases. */
  function localSections(since) {
    var docs = read(DOCS, "{}");
    var out = [];
    Object.keys(docs).forEach(function (hash) {
      var mine = docs[hash] && docs[hash].sections;
      if (!mine || typeof mine !== "object") return;
      Object.keys(mine).forEach(function (id) {
        var when = Number(mine[id]) || 0;
        if (when <= since) return;
        out.push({ hash: hash, section: String(id), at: when, seen: when });
      });
    });
    return out;
  }

  function applySections(rows) {
    var docs = read(DOCS, "{}");
    var touched = false;
    rows.forEach(function (row) {
      if (!row.hash || !row.section) return;
      var here = docs[row.hash];
      // A finished section for a document this browser has never met still counts, and
      // the ledger reads the record rather than the page — so the record is made. It is
      // nameless until a `docs` row arrives with the title, which the same exchange
      // carries; `applyDocs` fills it in without touching what is here.
      if (!here) here = docs[row.hash] = { title: "", language: "", updated: 0 };
      if (!here.sections || typeof here.sections !== "object") here.sections = {};
      var mine = Number(here.sections[row.section] || 0);
      if (row.gone) {
        // Later wins, as everywhere: an un-finish older than the finish it would undo
        // is a press this browser has already moved past.
        if (mine && Number(row.seen || 0) > mine) {
          delete here.sections[row.section];
          touched = true;
        }
        return;
      }
      if (Number(row.at || 0) > mine) {
        here.sections[row.section] = Number(row.at);
        touched = true;
      }
    });
    if (touched) write(DOCS, docs);
    return touched;
  }

  /* Where the reader left off in each text (targum-internal#430): the part, the sentence
     in front of them and the second of its recording, one record a text. `reader.js`
     writes it through `api.place` as the reader reads; it travels as one row a text, and
     the newer record wins in both directions, so the device read on last is the one that
     says where Continue goes. Kept here rather than only on the account so a reader who
     is signed out still has a Continue, and capped so the store does not grow for every
     text ever opened. */
  var PLACES = "targum:places"; // { hash: { section, path, segment, seconds, at } }
  var PLACES_KEPT = 100;

  function localPlaces(since) {
    var places = read(PLACES, "{}");
    var out = [];
    Object.keys(places).forEach(function (hash) {
      var place = places[hash] || {};
      var when = Number(place.at || 0);
      if (when <= since) return;
      out.push({
        hash: hash,
        section: String(place.section || ""),
        path: place.path || "",
        segment: place.segment || "",
        seconds: Number(place.seconds || 0),
        at: when,
        seen: when,
      });
    });
    return out;
  }

  function applyPlaces(rows) {
    var places = read(PLACES, "{}");
    var touched = false;
    rows.forEach(function (row) {
      if (!row.hash) return;
      var mine = Number((places[row.hash] || {}).at || 0);
      if (row.gone) {
        if (mine && Number(row.seen || 0) > mine) {
          delete places[row.hash];
          touched = true;
        }
        return;
      }
      if (Number(row.at || 0) <= mine) return;
      places[row.hash] = {
        section: String(row.section || ""),
        path: row.path || "",
        segment: row.segment || "",
        seconds: Number(row.seconds || 0),
        at: Number(row.at),
      };
      touched = true;
    });
    if (touched) write(PLACES, places);
    return touched;
  }

  // Every day this browser knows about, or just today.
  //
  // The other collectors filter on `since` by comparing each record's own `seen` stamp
  // against the watermark. A day has no such stamp — the value beside it is a constant,
  // and deriving one from the day string would be a UTC midnight standing in for the
  // reader's, which is the wrong day for half the world. So the rule is positional
  // instead: on a full exchange send everything, and on any other send today, because
  // today's is the only entry this browser can have written since it last pushed.
  function localDays(since) {
    var days = read(DAYS, "{}");
    var keys = Object.keys(days);
    if (since) {
      keys = keys.filter(function (day) {
        return day === today();
      });
    }
    // `seen: 0`, deliberately. The account's merge rule is "an older edit does not
    // overwrite a newer one", compared on `seen` — so a zero means the first push of a
    // day writes it and every push after that is skipped rather than rewriting the same
    // row under a fresh revision all afternoon. A day has no edit time to report anyway:
    // it either happened or it did not.
    return keys.map(function (day) {
      return { day: day, count: 1, seen: 0 };
    });
  }

  function tombstones(since) {
    var gone = read(GONE, "{}");
    var words = [];
    var phrases = [];
    var meanings = [];
    var sections = [];
    Object.keys(gone).forEach(function (name) {
      var when = Number(gone[name]) || 0;
      if (when <= since) return;
      if (name.indexOf("w:") === 0) {
        var rest = name.slice(2);
        var cut = rest.indexOf(":");
        words.push({
          language: rest.slice(0, cut),
          lemma: rest.slice(cut + 1),
          gone: 1,
          seen: when,
        });
      } else if (name.indexOf("m:") === 0) {
        // Three parts, not two: a meaning is named by a pair of languages and a term,
        // and a term can hold a colon of its own — `phrase:<id>`. Split from the left
        // twice and take the rest whole, or a phrase's reading loses its own name.
        var about = name.slice(2).split(":");
        var term = about.slice(2).join(":");
        if (about.length > 2 && term) {
          meanings.push({
            source: about[0],
            target: about[1],
            term: term,
            gone: 1,
            seen: when,
          });
        }
      } else if (name.indexOf("p:") === 0) {
        phrases.push({ id: name.slice(2), gone: 1, seen: when });
      } else if (name.indexOf("s:") === 0) {
        // A section un-finished. Two parts and the document hash has no colon in it,
        // so this splits from the left once and takes the rest whole.
        var mine = name.slice(2);
        var split = mine.indexOf(":");
        if (split > 0) {
          sections.push({
            hash: mine.slice(0, split),
            section: mine.slice(split + 1),
            gone: 1,
            seen: when,
          });
        }
      }
    });
    return { words: words, phrases: phrases, meanings: meanings, sections: sections };
  }

  /* --- taking what the account has ------------------------------------------ */

  // A name this browser has already said is gone, more recently than the account's
  // record of it, stays gone: a word that moved to a new name under an annotator change
  // (`vocab.js`, targum-internal#141) must not come back under the old one from a device
  // that has not opened that text yet. The same rule the account applies on a push —
  // the newer edit stands — applied here on the way in.
  function buried(name, seen) {
    return Number(read(GONE, "{}")[name] || 0) >= Number(seen || 0);
  }

  function applyWords(rows) {
    var stores = {};
    var touched = false;
    rows.forEach(function (row) {
      var name = VOCAB + row.language;
      if (!stores[name]) stores[name] = read(name, "{}");
      var store = stores[name];
      var here = store[row.lemma];
      if (here && touchedAt(here) >= Number(row.seen || 0)) return;
      if (!row.gone && buried("w:" + row.language + ":" + row.lemma, row.seen)) return;
      touched = true;
      if (row.gone) {
        delete store[row.lemma];
        remember("w:" + row.language + ":" + row.lemma, Number(row.seen || 0));
        return;
      }
      store[row.lemma] = {
        status: row.status,
        surface: row.surface || "",
        band: row.band || "",
        // Rebuilt from a named list, so anything not named here is dropped on every sync.
        learned: row.learned ? 1 : 0,
        source: row.source || "",
        confirmed: row.confirmed ? 1 : 0,
        at: row.at || 0,
        seen: row.seen || 0,
      };
      // Known by ear (targum-internal#536): kept only where it is, so a word without it
      // is the record it always was.
      if (row.ear) store[row.lemma].ear = 1;
      // And what it came with in its line (targum-internal#782), the same way.
      if (row.frame) store[row.lemma].frame = row.frame;
      seed(row.language, row.lemma, row);
    });
    Object.keys(stores).forEach(function (name) {
      write(name, stores[name]);
    });
    flushSeeds();
    return touched;
  }

  function applyMeanings(rows) {
    var stores = {};
    var touched = false;
    rows.forEach(function (row) {
      if (!row.source || !row.target || !row.term) return;
      var name = MEANINGS + row.source + ":" + row.target;
      if (!stores[name]) stores[name] = read(name, "{}");
      var store = stores[name];
      var here = store[row.term];
      if (here && touchedAt(here) >= Number(row.seen || 0)) return;
      if (
        !row.gone &&
        buried("m:" + row.source + ":" + row.target + ":" + row.term, row.seen)
      ) {
        return;
      }
      touched = true;
      if (row.gone) {
        delete store[row.term];
        remember("m:" + row.source + ":" + row.target + ":" + row.term, Number(row.seen || 0));
        return;
      }
      store[row.term] = {
        meaning: row.meaning || "",
        note: row.note || "",
        at: row.at || 0,
        seen: row.seen || 0,
      };
    });
    Object.keys(stores).forEach(function (name) {
      write(name, stores[name]);
    });
    return touched;
  }

  /* The other half of the move out of the word and into the pair.
   *
   * A browser that has had these words locally has already moved its own; a browser
   * signing in for the first time has never seen them, and the only copy is the account's
   * — in the `meaning` and `note` columns, written before either knew which language it
   * was in. Read as English, the same reading the local move makes and for the same
   * reason: nothing was ever built into anything else.
   *
   * Only where the pair holds nothing already. A meaning this browser has under the pair
   * is one that knows its language, and a column that does not must never win over it.
   */
  var LEGACY_TARGET = "en";
  var seeds = {};

  function seed(source, term, row) {
    if (!row.meaning && !row.note) return;
    var name = "targum:meanings:" + source + ":" + LEGACY_TARGET;
    if (!seeds[name]) seeds[name] = { records: read(name, "{}"), changed: false };
    var into = seeds[name];
    if (into.records[term]) return;
    into.records[term] = {
      meaning: row.meaning || "",
      note: row.note || "",
      at: row.at || 0,
      seen: Number(row.seen || 0),
    };
    into.changed = true;
  }

  function flushSeeds() {
    Object.keys(seeds).forEach(function (name) {
      if (seeds[name].changed) write(name, seeds[name].records);
    });
    seeds = {};
  }

  function applyPhrases(rows) {
    var stores = {};
    var touched = false;
    // Which language each text is in, for filing a phrase's reading under its pair.
    var docs = read(DOCS, "{}");
    rows.forEach(function (row) {
      // A tombstone carries only the id, so the store it belongs to has to be found by
      // looking. There are not many, and this only runs on a delete from elsewhere.
      var name = row.document ? PICKED + row.document : null;
      var where = name ? [name] : names(PICKED);
      where.forEach(function (store_name) {
        if (!stores[store_name]) stores[store_name] = read(store_name, "{}");
        var store = stores[store_name];
        var segment = row.segment;
        if (!segment) {
          Object.keys(store).forEach(function (each) {
            (store[each] || []).forEach(function (pick) {
              if (pick.id === row.id) segment = each;
            });
          });
        }
        if (!segment) return;
        var list = store[segment] || (store[segment] = []);
        var at = -1;
        for (var i = 0; i < list.length; i++) if (list[i].id === row.id) at = i;
        if (at > -1 && touchedAt(list[at]) >= Number(row.seen || 0)) return;
        touched = true;
        if (row.gone) {
          if (at > -1) list.splice(at, 1);
          if (!list.length) delete store[segment];
          remember("p:" + row.id, Number(row.seen || 0));
          return;
        }
        var pick = {
          id: row.id,
          start: row.span_start || 0,
          end: row.span_end || 0,
          text: row.text || "",
          status: row.status,
          at: row.at || 0,
          seen: row.seen || 0,
        };
        if (at > -1) list[at] = pick;
        else list.push(pick);
        // A phrase knows which text it was cut from and the text knows its language.
        // Where it does not — a phrase pulled before its document — the reading is left
        // to the sentence's own translation, which is the right answer anyway.
        var source = ((docs[row.document] || {}).language || "").split("-")[0].toLowerCase();
        if (source) seed(source, "phrase:" + row.id, row);
      });
    });
    Object.keys(stores).forEach(function (name) {
      write(name, stores[name]);
    });
    flushSeeds();
    return touched;
  }

  function applyDocs(rows) {
    var docs = read(DOCS, "{}");
    var opened = read(OPENED, "{}");
    var touched = false;
    rows.forEach(function (row) {
      var here = docs[row.hash];
      if (here && Number(here.updated || 0) >= Number(row.updated || 0)) {
        // Still take a later opening: the two halves move independently.
        if (Number(row.opened || 0) > Number(opened[row.hash] || 0)) {
          opened[row.hash] = row.opened;
          touched = true;
        }
        // And a finish said on another device: later wins, as everywhere.
        if (Number(row.done || 0) > Number(here.done || 0)) {
          here.done = row.done;
          touched = true;
        }
        return;
      }
      touched = true;
      if (row.gone) {
        delete docs[row.hash];
        delete opened[row.hash];
        return;
      }
      docs[row.hash] = {
        title: row.title || "",
        language: row.language || "",
        updated: row.updated || 0,
        done: row.done || 0,
        // Carried across rather than rebuilt. This row is the document's own columns and
        // says nothing about which of its chapters are finished; writing the record
        // fresh without them threw away every finished chapter the moment a title
        // arrived from another device. Sections merge on their own, one row each.
        sections: (here && here.sections) || {},
      };
      if (Number(row.opened || 0) > Number(opened[row.hash] || 0)) opened[row.hash] = row.opened;
    });
    write(DOCS, docs);
    write(OPENED, opened);
    return touched;
  }

  // A union, and nothing else. There is no `gone` branch and no `remember()` call: a day
  // somebody read on is not a thing they can take back, so the only direction this moves
  // is more.
  function applyDays(rows) {
    var days = read(DAYS, "{}");
    var touched = false;
    rows.forEach(function (row) {
      if (!row.day || days[row.day]) return;
      days[row.day] = 1;
      touched = true;
    });
    if (touched) write(DAYS, days);
    return touched;
  }

  /* --- deletes -------------------------------------------------------------- */

  function remember(name, when) {
    var gone = read(GONE, "{}");
    gone[name] = when || Date.now();
    var cutoff = Date.now() - TOMBSTONE_DAYS * 24 * 60 * 60 * 1000;
    Object.keys(gone).forEach(function (each) {
      if (Number(gone[each]) < cutoff) delete gone[each];
    });
    write(GONE, gone);
  }

  /* --- talking to the account ----------------------------------------------- */

  /* `fresh`: `/account/me` is asked once for the whole page and shared with the other
     scripts on it (`keep.js`, targum-internal#484); a start after the reader changed what
     it says asks again. */
  function ask(path, body, keep, refusals, fresh) {
    var options = {
      method: body ? "POST" : "GET",
      headers: { "Content-Type": "application/json" },
      // Same origin, so the session cookie rides along; the key is still what proves
      // this page may drive the builder.
      credentials: "same-origin",
    };
    if (key) options.headers["X-Targum-Key"] = key;
    if (body) options.body = JSON.stringify(body);
    // Outlives the page: a press that is followed by a change of page must still arrive.
    if (keep) options.keepalive = true;
    var address = path + (key ? "?k=" + encodeURIComponent(key) : "");
    var sent =
      path === "/account/me" && !body && window.targumMe
        ? window.targumMe(address, options, fresh)
        : fetch(address, options);
    return sent.then(function (
      response
    ) {
      // `refusals`: a 4xx with a sentence in it is the answer, not a failure. Sign-in is
      // refused for an account inside its seven days with the one way to keep it, and
      // that sentence has to reach the field (targum-internal#469, B3).
      if (refusals && response.status >= 400 && response.status < 500) {
        return response.json().catch(function () {
          throw new Error(String(response.status));
        });
      }
      if (!response.ok && response.status !== 401) throw new Error(String(response.status));
      return response.json();
    });
  }

  function announce(changed) {
    listeners.forEach(function (listener) {
      try {
        listener(changed);
      } catch (e) {}
    });
  }

  /* Everything about the person who was signed in, off this browser.
   *
   * A keep-list rather than a drop-list, and that is the whole point: the drop-list
   * this replaces named six keys and missed six others, including `targum:master` and
   * `targum:saved:` — the vocabulary store from before it was reshaped, still holding
   * the words — and `targum:language`, which is a record of what someone reads. A list
   * of things to delete goes stale every time a key is added; a list of things to keep
   * fails safe instead.
   *
   * Nothing survives today. The theme was the one survivor until there was one look
   * (2026-09-19, design.md §12); the list stays, empty, because the next display
   * preference belongs in it and a drop-list is still the wrong shape.
   */
  var KEEP = [];

  /* The second copy of the same record, emptied the same way (2026-10-10).
   *
   * A reader mirrors every write into IndexedDB (`durable.js`), and sign-out happens on
   * a page that is not a reader, where `targumForget` is `keep.js`'s and knows only
   * `localStorage`. So the shelf outlived every sign-out, and the next reader opened put
   * the last account's words, deletes and `targum:sync` back over whoever had signed in
   * since: David's own account drawn empty from a test account's emptied list, until
   * sync saw the email did not match and pulled everything again.
   *
   * Resolves once the shelf has committed, or after a second whatever happened: the
   * page goes on to navigate, and a sign-out held hostage by a wedged database is worse
   * than the reader's own check (`durable.js`) catching what this missed. */
  var SHELF_DB = "targum";
  var SHELF = "kept";

  function clearShelf() {
    return new Promise(function (done) {
      var finished = false;
      function finish() {
        if (finished) return;
        finished = true;
        done();
      }
      setTimeout(finish, 1000);
      var ask;
      try {
        ask = indexedDB.open(SHELF_DB, 1);
      } catch (e) {
        return finish();
      }
      ask.onupgradeneeded = function () {
        if (!ask.result.objectStoreNames.contains(SHELF)) ask.result.createObjectStore(SHELF);
      };
      ask.onerror = finish;
      ask.onsuccess = function () {
        var db = ask.result;
        var deal;
        try {
          deal = db.transaction(SHELF, "readwrite");
        } catch (e) {
          db.close();
          return finish();
        }
        var store = deal.objectStore(SHELF);
        var listed = store.getAllKeys();
        listed.onsuccess = function () {
          listed.result.forEach(function (name) {
            name = String(name);
            if (name.indexOf("targum:") === 0 && KEEP.indexOf(name) < 0) store.delete(name);
          });
        };
        deal.oncomplete = function () {
          db.close();
          finish();
        };
        deal.onerror = deal.onabort = function () {
          db.close();
          finish();
        };
      };
    });
  }

  function clearLocal() {
    var doomed = [];
    try {
      for (var i = 0; i < localStorage.length; i++) {
        var name = localStorage.key(i);
        if (name && name.indexOf("targum:") === 0 && KEEP.indexOf(name) < 0) doomed.push(name);
      }
    } catch (e) {
      return Promise.resolve();
    }
    doomed.forEach(drop);
    // And the texts saved for offline: they are the reader's own as much as the words
    // are. Waited on as the shelf is, and for no longer than it: a film takes a moment
    // to delete, and the next page must not be held for one.
    var offline = null;
    try {
      if (window.TargumOffline) offline = window.TargumOffline.removeAll();
    } catch (e) {}
    var capped = new Promise(function (done) {
      setTimeout(done, 1500);
      Promise.resolve(offline).then(done, done);
    });
    return Promise.all([clearShelf(), capped]).then(function () {});
  }

  /* A page still running for somebody who is no longer signed in here: another tab
   * signed out and in again as somebody else, so `localStorage` and the session cookie
   * are the new account's while this page holds the old one's in memory. Nothing it has
   * may go up — it would land in the new account — so it is drawn again as the
   * account that is here now. Once per page. */
  var reloading = false;
  function anotherAccount() {
    if (reloading) return;
    reloading = true;
    api.who = null;
    try {
      location.reload();
    } catch (e) {}
  }

  /* How often a place goes up while somebody reads: at most once every half minute,
   * and once more as the page is hidden or left. A scroll settles every second or so and
   * a recording moves every five, so pushing each one would be a request a second for as
   * long as somebody reads; the browser has the place to the second regardless, and the
   * account only needs it by the time the reader picks up another device — which is
   * after this one has been put down, and putting it down is the push that matters. */
  var PLACE_EVERY = 30 * 1000;
  var placeTimer = null;
  var placeOwed = false;
  var placeWatching = false;

  function placeNow(leaving) {
    if (placeTimer) {
      clearTimeout(placeTimer);
      placeTimer = null;
    }
    if (!placeOwed || !api.who) return;
    // On the way out the page will not wait for a reply, so a push already in flight is
    // no reason to hold this one back: the merge keeps the newer of the two either way.
    if (busy && !leaving) {
      again = true;
      return;
    }
    exchange(false, leaving);
  }

  function placeSoon() {
    placeOwed = true;
    // Listened for from the first place onwards, not from load: the reader writes its
    // last place from its own `pagehide`, registered before this, and listeners run in
    // the order they were added — so this one finds that place already written.
    if (!placeWatching) {
      placeWatching = true;
      window.addEventListener("pagehide", function () {
        placeNow(true);
      });
      document.addEventListener("visibilitychange", function () {
        if (document.visibilityState === "hidden") placeNow(true);
      });
    }
    if (!api.who || placeTimer) return;
    placeTimer = setTimeout(function () {
      placeTimer = null;
      placeNow(false);
    }, PLACE_EVERY);
  }

  /* `pull`: this exchange is the one a page waits on to know the account's list is in
     this browser (the first start's, and a Try again), so whether it came back is kept
     as `api.pulled`. A failed one moves nothing: no store is written, `pushed` and
     `revision` stay where they were, and whatever was here is still here and still owed
     (targum-internal#725). */
  function exchange(full, leaving, pull) {
    // Whatever place is owed rides on this push, whichever page asked for it.
    placeOwed = false;
    var was = state();
    if (api.who && was.email !== api.who.email) {
      anotherAccount();
      return Promise.resolve(false);
    }
    var since = full ? 0 : Number(was.pushed || 0);
    var mark = Date.now();
    var dead = tombstones(since);
    var body = {
      // Whose record this is, as this page knows it: the account refuses a push meant
      // for anybody but whoever the cookie says, which is what keeps a page left open
      // from before a change of account from writing into the new one.
      who: was.email || "",
      since: full || Number(was.mended || 0) < MENDED ? 0 : Number(was.revision || 0),
      words: localWords(since).concat(dead.words),
      meanings: localMeanings(since).concat(dead.meanings),
      phrases: localPhrases(since).concat(dead.phrases),
      docs: localDocs(since),
      days: localDays(since),
      sections: localSections(since).concat(dead.sections),
      places: localPlaces(since),
    };
    busy = true;
    return ask("/sync", body, !!leaving)
      .then(function (answer) {
        busy = false;
        if (!answer || answer.signedIn === false) {
          if (pull) api.pulled = false;
          return false;
        }
        // Any answered exchange is a pull: it brings everything since `revision`. So a
        // push that answers after a failed load (`touched`, `flush`) says the list is
        // had, and a page still saying it could not be is told (qa-claude on #1231).
        var wasUnpulled = api.pulled === false;
        api.pulled = true;
        // What the account holds now, rather than what it held before this push.
        if (api.who && answer.counts) api.who.counts = answer.counts;
        var changed = applyWords(answer.words || []);
        // After the words: a word's meaning may have been seeded from the account's own
        // older columns on the way past, and a row that knows its language wins over it.
        changed = applyMeanings(answer.meanings || []) || changed;
        changed = applyPhrases(answer.phrases || []) || changed;
        changed = applyDocs(answer.docs || []) || changed;
        // After the documents: `applyDocs` rewrites a record wholesale when the row it
        // has is newer, and it writes no `sections` key — so folding the sections in
        // afterwards is what keeps a chapter from being dropped by a title arriving.
        changed = applySections(answer.sections || []) || changed;
        changed = applyDays(answer.days || []) || changed;
        changed = applyPlaces(answer.places || []) || changed;
        write(STATE, { email: was.email, revision: answer.revision, pushed: mark, mended: MENDED });
        if (wasUnpulled && !pull) announce(!!changed);
        if (again) {
          again = false;
          exchange(false);
        }
        return changed;
      })
      .catch(function (error) {
        busy = false;
        if (pull) api.pulled = false;
        if (error && error.message === "409") {
          anotherAccount();
          return false;
        }
        // Offline, or the server went away. The browser keeps working from its own
        // store and everything unsent is still unsent, because `pushed` did not move.
        return false;
      });
  }

  /* The account that answered, taken in: what it reads and learns, the rung it named,
   * its language, and then its record. `asked` is the language this page started on, so
   * a press made while the account was answering is not undone by the answer. */
  function adopt(me, asked) {
    write(READS, me.reads || []);
    write(LEARNING, me.learning || []);
    write(ITSELF, me.meaningsInItself || []);
    // The rung they named on arrival, a plain string, for the Library's first band
    // on a browser that never drew the arrival (targum-internal#306, 2026-09-19).
    // Adopted and never cleared from here, as Learn does with the subjects.
    if (me.declared) {
      try {
        targumKeep("targum:declared", String(me.declared));
      } catch (e) {}
    }
    // French's and Russian's, each under its own key (targum-internal#631; `charts.declaredKey`).
    Object.keys(me.declaredBy || {}).forEach(function (code) {
      if (code === "he" || !me.declaredBy[code]) return;
      try {
        targumKeep("targum:declared:" + code, String(me.declaredBy[code]));
      } catch (e) {}
    });
    // The language chosen on another device, for the next page this one opens. Not
    // the page already drawn: redrawing under somebody's hand is worse than one
    // page in the language they last saw here.
    //
    // And not over a press made on this page while the account was answering: the
    // account's answer is from before it, and would put the reader back where they
    // just left (2026-09-14).
    //
    // And not over a language this page arrived carrying, from the corner of a text
    // (design.md §12, 2026-10-07): that is a press too, made one page ago, and the
    // account is told of it now that there is somebody to tell — with leave to turn
    // the language on, because the text may be the first thing they have in it.
    var carried =
      window.TargumLang && typeof window.TargumLang.carried === "function"
        ? window.TargumLang.carried()
        : "";
    if (carried) {
      api.language(carried, true);
    } else if (me.language && local("targum:language") === asked) {
      try {
        localStorage.setItem("targum:language", me.language);
      } catch (e) {}
    }
    var fresh = !state().email;
    write(STATE, {
      email: me.email,
      revision: fresh ? 0 : state().revision,
      pushed: fresh ? 0 : state().pushed,
      mended: fresh ? 0 : state().mended,
    });
    // First sync on this browser sends everything: whatever was kept while
    // signed out is claimed by the account rather than stranded.
    return exchange(fresh, false, true);
  }

  /* --- what the pages call -------------------------------------------------- */

  var started = null;

  var api = {
    // Called by a page that wants to know when the account handed it something.
    onChange: function (listener) {
      listeners.push(listener);
    },

    // Whoever is signed in, or null. Resolved once and reused.
    who: null,

    // Whether the first start reached the account and finished: false while it is asked,
    // and after a refusal or a dropped connection.
    reached: false,
    // Whether the last start could not reach the account at all (a throw, a 5xx).
    unreached: false,
    // Whether the account's list came back and is in this browser: null until a signed-in
    // start has asked, false when `/sync` failed after `/account/me` answered (a 500, the
    // connection dropping between the two). `reached` alone read that as an answered,
    // empty account, and Your Words drew "0 on your list" over a reader's whole list
    // (targum-internal#725). What this browser holds is untouched either way.
    pulled: null,

    // True once the server has said this browser is signed out where an account is
    // needed: hosted, or a machine with an account on it. A fresh install with nobody to
    // sign into is never signed out, and works as it did.
    signedOut: false,
    // Where the waitlist is, for a signed-out page to offer beside Sign in: "" where the
    // front door takes no address (beta review RDR-01, 2026-11-03).
    join: "",

    /* Which room they read in. On the account rather than in this browser, and for a
       blunt reason: `clearLocal()` below deletes every `targum:*` key on
       sign-out, on purpose, so a local preference would be forgotten every time somebody
       signed out on their own machine. */

    // `fresh`: the reader has just changed something the account's answer carries, so the
    // page's shared answer is out of date and is asked again.
    start: function (fresh) {
      var asked = local("targum:language");
      var going = ask("/account/me", null, false, false, !!fresh)
        .then(function (me) {
          api.who = me && me.signedIn ? me : null;
          api.signedOut = !api.who && !!(me && me.signedOut);
          // Where the waitlist is, while the front door takes an address (RDR-01).
          api.join = (api.signedOut && me && typeof me.join === "string" && me.join) || "";
          if (!api.who) return false;
          var was = state();
          // Another person signed in on this browser. Nothing of theirs is mixed in
          // with what is already here, and none of what is here goes up with it. First,
          // before anything of the new account is written: swept after, it took the
          // languages they read with it.
          if (was.email && was.email !== me.email) {
            return clearLocal().then(function () {
              // Swept with the rest: what this page arrived holding was theirs.
              return adopt(me, "");
            });
          }
          return adopt(me, asked);
        })
        .then(function (changed) {
          // The account answered and this browser holds what it said (Your Words QA,
          // 2026-10-20): a page with nothing in this browser can tell an empty list from
          // one it could not fetch.
          api.reached = true;
          api.unreached = false;
          announce(!!changed);
          return changed;
        })
        .catch(function () {
          // Not reached: who is signed in is unknown, which is not "nobody". The corner
          // keeps the initials it held and the account page says it could not reach the
          // account rather than asking to sign in (targum-internal#469, B1).
          api.unreached = true;
          announce(false);
          return false;
        });
      started = going;
      return going;
    },

    /* The first start's answer, for a page that must not say "nothing yet" before the
       account has had its say: signing in on an empty browser is the new phone, and
       everything is about to arrive. Resolves with whether anything did. */
    settled: function () {
      return started || api.start();
    },

    /* Whether a page may ask the account's own routes on its own — `/jobs`, a chat's
       list, `/offline.json`, `/voice`, a chapter fetched ahead — once the account has had
       its say. Signed out each answered 401 or 403 and the console logged it on every
       reader and series page (QA 2026-10-11). A press is still sent: what it is refused
       with is what the reader is told. */
    mayAsk: function () {
      return api.settled().then(
        function () {
          return !api.signedOut;
        },
        function () {
          return true;
        }
      );
    },

    /* How many changes this browser holds that the account has not had: what the
       connection's banner counts while there is none (design.md §12, 2026-10-09). The
       same rows a push would send, counted rather than sent. Nothing for somebody who
       has never signed in here, whose browser is the whole of the record. */
    owed: function () {
      var was = state();
      if (!was.email) return 0;
      var since = Number(was.pushed || 0);
      var dead = tombstones(since);
      return (
        localWords(since).length +
        localMeanings(since).length +
        localPhrases(since).length +
        localDocs(since).length +
        localDays(since).length +
        localSections(since).length +
        localPlaces(since).length +
        dead.words.length +
        dead.meanings.length +
        dead.phrases.length +
        dead.sections.length
      );
    },

    /* Of those, the words alone: the one thing the shelf's figures are measured against
       (`Store.marked`), so the one thing home waits to push before it asks for the shelf
       (targum-internal#555). A place, a day or an opened text owed changes no figure on it,
       and waiting on them cost every reader back from a text a round trip or two. */
    owedWords: function () {
      var was = state();
      if (!was.email) return 0;
      var since = Number(was.pushed || 0);
      return localWords(since).length + tombstones(since).words.length;
    },

    /* Everything owed, now: what the connection coming back asks for. A page that was
       opened with no connection never heard who is signed in, so it asks first, and
       the first exchange after that sends whatever was kept meanwhile. Resolves once
       the push has been answered, or has failed. */
    /* The account's list asked again, in place: the Try again beside a list drawn from
       this browser because the first pull failed. Resolves with whether anything
       arrived, and says so to the page as the first start does. */
    pullAgain: function () {
      if (!api.who) return api.start(true);
      clearTimeout(pending);
      return exchange(false, false, true).then(function (changed) {
        if (api.pulled) announce(!!changed);
        return changed;
      });
    },

    flush: function () {
      if (!api.who) return api.start();
      clearTimeout(pending);
      // Even with one in flight: the merge keeps the newer of the two either way, and
      // the band that waits on this should not wait on a push it did not start.
      return exchange(false);
    },

    // After any local change. Batched, because marking five words in a sentence is
    // five calls to this and should be one request.
    touched: function () {
      if (!api.who) return;
      if (busy) {
        again = true;
        return;
      }
      clearTimeout(pending);
      pending = setTimeout(function () {
        exchange(false);
      }, 1200);
    },

    /* Where the reader is in a text, as they read it (targum-internal#430). `fields` is
       any of `section`, `path`, `segment` and `seconds`; what it leaves out is kept,
       except that a different part starts at its own top. Written to this browser at
       once, signed in or out, and pushed on the half-minute rule above. A call that
       moves nothing writes nothing, so a reader sitting still sends nothing. */
    place: function (hash, fields) {
      if (!hash || !fields) return;
      var all = read(PLACES, "{}");
      var was = all[hash] || {};
      var section = fields.section !== undefined ? String(fields.section) : String(was.section || "");
      var moved = section !== String(was.section || "");
      function kept(name, empty) {
        if (fields[name] !== undefined) return fields[name];
        return moved ? empty : was[name] === undefined ? empty : was[name];
      }
      var next = {
        section: section,
        path: String(kept("path", "")),
        segment: String(kept("segment", "")),
        seconds: Math.round((Number(kept("seconds", 0)) || 0) * 100) / 100,
        // Past the last push's watermark, always: a place written in the millisecond an
        // exchange began would otherwise sit at the mark and never be sent.
        at: Math.max(Date.now(), Number(state().pushed || 0) + 1),
      };
      if (
        all[hash] &&
        next.section === String(was.section || "") &&
        next.path === String(was.path || "") &&
        next.segment === String(was.segment || "") &&
        next.seconds === Number(was.seconds || 0)
      ) {
        return;
      }
      all[hash] = next;
      Object.keys(all)
        .sort(function (a, b) {
          return Number(all[b].at || 0) - Number(all[a].at || 0);
        })
        .slice(PLACES_KEPT)
        .forEach(function (stale) {
          delete all[stale];
        });
      write(PLACES, all);
      placeSoon();
    },

    // Where the reader left off in one text, as this browser has it, or null.
    placeOf: function (hash) {
      var place = read(PLACES, "{}")[hash];
      return place ? place : null;
    },

    // The last `n` texts the reader was in, newest first, as this browser has them: what
    // home's Continue falls back to for somebody signed out.
    places: function (n) {
      var all = read(PLACES, "{}");
      return Object.keys(all)
        .map(function (hash) {
          var place = all[hash] || {};
          return {
            hash: hash,
            section: String(place.section || ""),
            path: place.path || "",
            segment: place.segment || "",
            seconds: Number(place.seconds || 0),
            at: Number(place.at || 0),
          };
        })
        .sort(function (a, b) {
          return b.at - a.at;
        })
        .slice(0, n || 5);
    },

    // A word or phrase taken off the list. Recorded even when signed out, so that
    // signing in later does not resurrect it.
    forgetWord: function (language, lemma) {
      remember("w:" + language + ":" + lemma, Date.now());
    },
    forgetPhrase: function (id) {
      if (id) remember("p:" + id, Date.now());
    },

    // A section un-finished at its own foot. Recorded the way a dropped word is, so that
    // another device does not push the finish back and un-do the undo.
    forgetSection: function (hash, section) {
      if (hash && section) remember("s:" + hash + ":" + section, Date.now());
    },

    // A word's meanings, in every language they were written in, taken off with the
    // word. Left behind, a meaning with no word under it kept a language in the
    // definitions switcher after the last word learned through it was gone.
    forgetMeanings: function (source, term) {
      var head = "targum:meanings:" + source + ":";
      var names = [];
      try {
        for (var i = 0; i < localStorage.length; i++) {
          var name = localStorage.key(i) || "";
          if (name.indexOf(head) === 0) names.push(name);
        }
      } catch (e) {
        return;
      }
      names.forEach(function (name) {
        var records = read(name, "{}");
        if (!(term in records)) return;
        delete records[term];
        write(name, records);
        remember("m:" + source + ":" + name.slice(head.length) + ":" + term, Date.now());
      });
    },

    signIn: function (email) {
      // The language the link is written in: what this browser reads into (#186).
      var into = "";
      try {
        into = localStorage.getItem("targum:into") || "";
      } catch (e) {}
      return ask("/account/sign-in", { email: email, into: into }, false, true);
    },

    signOut: function () {
      return ask("/account/sign-out", {}).then(function () {
        // The point of signing out is that the next person to open this browser is
        // shown nothing. Leaving the words behind would defeat the whole exercise —
        // in either copy, and before the page that called this moves on.
        api.who = null;
        return clearLocal().then(function () {
          return true;
        });
      });
    },
  };

  /* Which languages this account is offered a translation into.
   *
   * Everything, until the account has answered — a page drawn before the answer arrives
   * offers what it always offered, and the server refuses anything the account may not
   * have whatever the picker was showing. A picker is not a boundary; this is only what
   * it is polite to show.
   */
  api.reads = function () {
    return (api.who && api.who.reads) || null;
  };

  // And which it is learning, the same way.
  api.learning = function () {
    return (api.who && api.who.learning) || null;
  };

  // The language menu's press, kept on the account (2026-09-13). Nothing for somebody
  // signed out: the browser keeps it, as it always did.
  //
  // `add` turns the language on where the account has not ticked it, for a text left by
  // its corner (2026-10-07); the menu itself never asks for that. The answer carries the
  // account's list, mirrored here so the next page offers what was turned on.
  api.language = function (code, add) {
    if (!api.who || !code) return Promise.resolve(null);
    var body = add ? { language: code, add: true } : { language: code };
    // Kept alive: the conversation reloads on the press, and a request cut off by the
    // page going left the account in the old language, which the next page then took.
    return ask("/account/language", body, true)
      .then(function (answer) {
        if (answer && answer.learning && answer.learning.length) {
          write(LEARNING, answer.learning);
          if (api.who) api.who.learning = answer.learning;
        }
        return answer;
      })
      .catch(function () {
        return null;
      });
  };

  /* A language to build into that this account will actually be allowed. What somebody
   * last read into is remembered in this browser and the account is the authority, so
   * the two can disagree — a marking taken back, or a browser signed into somebody
   * else's account. English is the fallback, being the one everybody is offered.
   */
  api.into = function (wanted) {
    var allowed = api.reads();
    if (!wanted) return "en";
    if (!allowed || allowed.indexOf(wanted) >= 0) return wanted;
    return "en";
  };

  window.TargumSync = api;
})();
