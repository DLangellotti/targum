#!/usr/bin/env bash
# Put the built Talmud corpus on the box.
#
#   TARGUM_HOST=root@targum.page ./deploy/ship-talmud.sh
#
# The parasha's division (ship-parasha.sh): cut on a laptop, read on a box. The Bavli is
# cut an amud a reader by `targum talmud build`, which spends nothing and asks no model
# anything, and the box never builds an amud: it serves what this sends. This only
# carries what is already built. Run `targum talmud build` first.
#
# Only the readers travel. Each amud's folder on the laptop also keeps what its reader
# was built from (document.json, annotation.json and the rest), which is what lets a
# re-cut skip the fetching; the box reads none of it, so it stays here, which is most of
# the corpus's size.
set -euo pipefail

HOST="${TARGUM_HOST:?set TARGUM_HOST=user@box}"
REMOTE="${TARGUM_REMOTE_TALMUD:-/var/lib/targum/talmud}"
DOMAIN="${DOMAIN:-targum.page}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

# The box side runs as the service account, never as root (targum-internal#515), as
# ship-parasha.sh says why: the receiving rsync, the mkdir and the mv run as targum, and
# only the env file in /etc/targum and the restart are root's.
AS_TARGUM="runuser -u targum --"

LOCAL="${TARGUM_TALMUD_DIR:-$ROOT/targum-out/talmud}"
INDEX="$LOCAL/index.json"
[ -f "$INDEX" ] || { echo "no index at $INDEX — run targum talmud build" >&2; exit 1; }

# What the index lists, asked of the index rather than the directory: a folder on disk
# proves a build started, not that the amud came out whole (its stamp is written last).
COUNT="$(
  INDEX="$INDEX" LOCAL="$LOCAL" python3 - <<'PY'
import json, os, sys
index = json.load(open(os.environ["INDEX"], encoding="utf-8"))
listed = index.get("amudim") or []
missing = [
    f"{one['slug']}/{one['amud']}"
    for one in listed
    if not os.path.isfile(os.path.join(os.environ["LOCAL"], one["slug"], one["amud"], "reader", "index.html"))
]
if missing:
    print("not built: " + ", ".join(missing[:5]), file=sys.stderr)
    sys.exit(1)
print(len(listed))
PY
)"
[ "$COUNT" -gt 0 ] || { echo "the index lists no amudim" >&2; exit 1; }
echo "== $COUNT amudim =="

ssh "$HOST" "$AS_TARGUM mkdir -p '$REMOTE'"

# rsync, directly, as the parasha goes: each file lands under a temporary name and is
# renamed into place, so no reader is ever served half a file, and a rerun sends only
# what changed. The filter carries each amud's reader/ and the tractates' table, and
# nothing else of the folders. `--delete` takes away an amud the laptop no longer has;
# `--delete-excluded` is not used, so nothing the filter leaves out is touched on the box.
# Flags that exist in macOS's openrsync (rsync 2.6.9), as ship-parasha.sh says why.
echo "== copying =="
rsync -a --delete --stats --rsync-path="$AS_TARGUM rsync" \
  --include='/tractates.json' \
  --include='/*/' --include='/*/*/' --include='/*/*/reader/***' \
  --exclude='*' \
  "$LOCAL/" "$HOST:$REMOTE/" | tail -4

# The index last, always: it is what makes an amud exist as far as the server is
# concerned. Written to a neighbouring name and renamed, so the server never reads half.
echo "== index =="
rsync -q --rsync-path="$AS_TARGUM rsync" "$INDEX" "$HOST:$REMOTE/index.json.new"
ssh "$HOST" "$AS_TARGUM mv '$REMOTE/index.json.new' '$REMOTE/index.json'"

# Where the server looks. Without it `root()` falls back to the unit's working directory,
# and every amud 404s while the files sit in /var/lib. Appended only when absent, never
# rewritten: the file holds every secret the box has.
ssh "$HOST" "grep -q '^TARGUM_TALMUD_DIR=' /etc/targum/targum.env \
  || echo 'TARGUM_TALMUD_DIR=$REMOTE' >> /etc/targum/targum.env"
ssh "$HOST" "systemctl restart targum"

echo "== check =="
for attempt in $(seq 1 20); do
  curl -fsS --max-time 5 "https://$DOMAIN/health" 2>/dev/null | grep -q '"ok": *true' && break
  sleep 2
done
code="$(curl -s -o /dev/null -w '%{http_code}' "https://$DOMAIN/daf/Berakhot/2a")"
echo "   /daf/Berakhot/2a $code"
yomi="$(curl -s -o /dev/null -w '%{http_code} %{redirect_url}' "https://$DOMAIN/daf/yomi")"
echo "   /daf/yomi $yomi"
tag="$(curl -sS -D - -o /dev/null "https://$DOMAIN/daf/Berakhot/2a" | grep -i '^x-robots-tag' || true)"
echo "   ${tag:-no X-Robots-Tag — the daf is being offered to search engines}"
echo
echo "Out."
