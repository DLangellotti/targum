#!/usr/bin/env bash
# Ship the working tree to the box, restart, and prove it came back up.
#
#   TARGUM_HOST=root@targum.page ./deploy/deploy.sh
#
# One command, because a fiddly deploy is one that does not happen while an alpha
# reader is waiting on the fix.
set -euo pipefail

HOST="${TARGUM_HOST:?set TARGUM_HOST=user@box}"
DOMAIN="${DOMAIN:-targum.page}"

# Keep the connection talking while the box is silent. Something between here and the
# box drops a connection that says nothing for long enough — a plain TCP idle drop, not
# sshd, which reports `clientaliveinterval 0` — and the install below is minutes of
# nothing said while the box pulls torch. It was the rebuild that showed this first: an
# annotator rename re-annotates every text by design, two hours of silence on a box with
# no GPU, and the connection went with it. The rebuild no longer holds a connection at all
# (see the box-side block), and this stays for everything that still does. Two hours at
# sixty seconds is 120 unanswered probes before the client gives up. targum-internal#177.
SSH_OPTS=(-o ServerAliveInterval=60 -o ServerAliveCountMax=120)
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

# What is being shipped, by whom, and when, said once and read by three things on the
# box: the database copy taken before the install, the wheel kept for rollback.sh, and
# the line in deploys.log (targum-internal#482). A tree with changes nobody committed is
# not the commit it sits on, so it says so in every name. WHO is the laptop's own
# account name, never anything read from the vault.
SHA="$(git rev-parse HEAD)"
KEEP_AS="${SHA:0:12}"
# Tracked changes only: an untracked file outside src/ never reaches the wheel, and the
# main checkout always holds a few, which made every deploy from it read as -dirty.
if [ -n "$(git status --porcelain --untracked-files=no)" ]; then
  SHA="$SHA-dirty"
  KEEP_AS="$KEEP_AS-dirty"
fi
STAMP="$(date -u +%Y%m%dT%H%M%SZ)"
WHO="$(id -un | tr -cd 'A-Za-z0-9._-')"
WHO="${WHO:-unknown}"

echo "== checks, before anything leaves this machine =="
# Deploying a tree that fails its own tests is how a bad afternoon starts.
#
# Quiet while they pass and loud when they do not. They used to be quiet either way, and
# a failure printed the word "checks" and nothing else — which says a check failed but
# not which one, so finding out meant running all three again by hand. The output is held
# and printed only if the command fails.
check() {
  local said
  if ! said="$("$@" 2>&1)"; then
    echo "   $* failed:" >&2
    echo "$said" | tail -40 >&2
    exit 1
  fi
}
# CI is the gate for the suite, and the laptop is not: a single-process run of the
# whole suite is killed for memory on an 8 GB machine (2026-09-06), and a deploy that
# dies in its preflight for a reason that is not the code is a deploy that does not
# happen. So the suite here may be stood down for a tree CI has already passed — and
# only for that exact tree: TARGUM_CHECKED must name the commit being shipped, and the
# tree must be clean, or the suite runs as it always did.
# The extras CI checks with, read from CI's own workflow so the two lists cannot drift.
# A deploy runs from a fresh worktree, whose `.venv` `uv run` makes with no extras at
# all, and mypy then failed on PIL, pypdf and mcp — a deploy stopped by its preflight for
# a reason that was not the code (2026-09-14, and again 2026-09-27). `--frozen` because a
# deploy installs what the lock says, never a fresh resolution of it.
EXTRAS="$(grep -m1 -oE 'uv sync( --extra [a-z-]+)+' .github/workflows/ci.yml | sed 's/^uv sync//')"
[ -n "$EXTRAS" ] || { echo "   no 'uv sync --extra' line in .github/workflows/ci.yml" >&2; exit 1; }
# shellcheck disable=SC2086 # the extras are separate words on purpose
check uv sync --frozen --inexact $EXTRAS
check uv run ruff check .
check uv run ruff format --check .
check uv run mypy
if [ "${TARGUM_CHECKED:-}" = "$(git rev-parse HEAD)" ] && [ -z "$(git status --porcelain)" ]; then
  echo "   suite: passed by CI at $(git rev-parse --short HEAD)"
else
  check uv run pytest -q
fi
echo "   clean"

echo "== secrets, from 1Password =="
# The box's keys come from the vault on every deploy, so rotating one is: change it in
# 1Password, deploy (targum-internal#326). Resolved here, before anything is built,
# because a key the vault cannot give is a deploy that should not start — and op names
# the item it could not read. Before this the box's file was edited by hand, and
# TARGUM_TTS_KEY was missing from all five versions of it without anything saying so.
command -v op >/dev/null || { echo "   no op here: brew install 1password-cli" >&2; exit 1; }
# Nobody need be at the fingerprint reader (David, 2026-09-27): as weekly-run.sh does, the
# vault is read as the targum-box service account when its token is in the login keychain
# (weekly.plist.example says how it gets there once). That account reads the targum vault
# and nothing else, cannot write to it, and every reference in box.env.op is in that vault.
# A token already in the environment is used as it is; with none anywhere, op falls back
# to the app's own unlock, as before.
if [ -z "${OP_SERVICE_ACCOUNT_TOKEN:-}" ] &&
  token="$(security find-generic-password -s targum-op-service-account -w 2>/dev/null)"; then
  export OP_SERVICE_ACCOUNT_TOKEN="$token"
  echo "   reading the vault as the targum-box service account"
fi
# Digits allowed after the first letter: rclone reads a remote from RCLONE_CONFIG_<NAME>_*,
# and a filter of [A-Z_] alone dropped any such line whose name held one, silently.
SECRETS="$(op inject -i deploy/box.env.op | grep -E '^[A-Z_][A-Z0-9_]*=')"
while IFS= read -r line; do
  if [ -z "${line#*=}" ]; then
    echo "   ${line%%=*} is empty in the vault" >&2
    exit 1
  fi
done <<<"$SECRETS"
echo "   $(grep -c . <<<"$SECRETS") keys"

echo "== build =="
rm -rf dist
# The about page reads `git log`, and a wheel has no repository to read. The counts are
# written into the package here, from this tree, and served from there on the box.
uv run python -c "from targum.about import stamp; stamp()"
# How targum's own tagging reads each written verb form (targum-internal#307): private,
# gitignored, and packed into the wheel like the stamp. Kept beside the catalogue so a
# deploy from a fresh worktree carries it too. Optional: a wheel without it draws the
# conjugation tables the binyan settles, and none of the ones only the readings settle.
BINYANS="${TARGUM_BINYANS:-$HOME/.targum/binyans.json}"
if [ -f "$BINYANS" ]; then
  cp "$BINYANS" src/targum/annotate/binyans.json
else
  echo "   no binyans.json at $BINYANS — fewer verbs will get a conjugation table" >&2
fi
# The topics lexicon (targum-internal#607), private and packed the same way. Optional: a
# wheel without it draws no topic anywhere, and Progress hides the section. A tagging run
# writes its output beside it under another name (topics-<run>.json); topics/1 is
# written to this path only once every row has a decision (targum-internal#606), so a
# run's unreviewed tags never ship. With no file here, a copy an earlier deploy left in
# the tree is removed, so it cannot ship in its place.
TOPICS="${TARGUM_TOPICS:-$HOME/.targum/topics.json}"
if [ -f "$TOPICS" ]; then
  cp "$TOPICS" src/targum/topics.json
else
  rm -f src/targum/topics.json
  echo "   no topics.json at $TOPICS — no topic is drawn on the box" >&2
fi
uv build --wheel >/dev/null
WHEEL="$(ls -t dist/*.whl | head -1)"
echo "   $(basename "$WHEEL")"
# The extras the box installs, said once for the export below and the install on the box.
# `print` is WeasyPrint, for the week's sheet as a PDF (targum-internal#415); it installs
# without Pango, and without Pango the sheet is refused in a sentence rather than the
# service failing — `provision.sh` puts Pango on the box.
BOX_EXTRAS="difficulty covers bring stress russian print"
# The lockfile's versions, as constraints for the box's install. uv tool install resolves
# the wheel's requirements fresh and ignores uv.lock, so a requirement with only a floor
# took whatever PyPI had that day: transformers 5.17.0 broke every Hebrew build on
# 2026-09-13 and stanza 1.15.0 stopped the rebuild at the first Russian text on
# 2026-10-01, both with CI green on the lockfile. With these the box gets the versions CI
# tested. Left out on purpose: torch, which the box takes from PyTorch's CPU index as a
# +cpu build CI never sees, and the CUDA packages (nvidia-*, triton) only the GPU build
# wants; and ru-core-news-lg, a URL pyproject already pins exactly.
CONSTRAINTS="dist/box-constraints.txt"
# shellcheck disable=SC2046 # one --extra per word
uv export --frozen --no-hashes --no-emit-project --no-header --no-annotate \
  $(printf -- '--extra %s ' $BOX_EXTRAS) \
  | grep -vE '^((torch|triton|ru-core-news-lg)([=; @]|$)|nvidia-)' > "$CONSTRAINTS"
echo "   $(wc -l < "$CONSTRAINTS" | tr -d ' ') versions pinned from uv.lock"

echo "== ship =="
# A deploy whose rebuild is still running on the box is refused here, before anything is
# sent: the keys merge below rewrites the env file that unit's later steps read, the
# covers land in the live thumbs directory, and the private catalogue would sit in /tmp.
# The same check runs again at the top of the box-side block, for a deploy started in
# between.
if ssh "${SSH_OPTS[@]}" "$HOST" "systemctl is-active --quiet targum-deploy.service"; then
  echo "   a deploy is already running on this box (targum-deploy.service); nothing was sent." >&2
  echo "   Its rebuild may be hours. Wait for it, or stop it, then deploy again:" >&2
  echo "     ssh $HOST journalctl -u targum-deploy -f" >&2
  exit 1
fi
scp -q "$WHEEL" "$CONSTRAINTS" "$HOST:/tmp/"
REMOTE_WHEEL="/tmp/$(basename "$WHEEL")"
REMOTE_CONSTRAINTS="/tmp/$(basename "$CONSTRAINTS")"
REMOTE_EXTRAS="$(printf '%s' "$BOX_EXTRAS" | tr ' ' ',')"
# The catalogue is private data, not code: it is not in the repository and not in the
# wheel. It travels from this machine's copy to the box, beside the secrets, where the
# service reads it by default.
CATALOGUE="${TARGUM_CATALOGUE:-$HOME/.targum/catalogue.json}"
if [ ! -f "$CATALOGUE" ]; then
  echo "no catalogue at $CATALOGUE — the library would be empty" >&2
  exit 1
fi
scp -q "$CATALOGUE" "$HOST:/tmp/catalogue.json"
# The publishers the chat may search — private data for the same reason, read from
# beside the catalogue by default. Optional, unlike the catalogue: a box without one
# has nowhere to search and says so, and nothing else changes.
SOURCES="${TARGUM_SOURCES:-$HOME/.targum/sources.json}"
if [ -f "$SOURCES" ]; then
  scp -q "$SOURCES" "$HOST:/tmp/sources.json"
else
  echo "no sources.json at $SOURCES — the chat will have no publishers to search" >&2
fi
# How hard each sentence of the library is (targum-internal#320), asked on this machine by
# scripts/sentence_levels.py and private for the same reason as the catalogue. Optional:
# a box without it suggests whole texts only, as it did before.
SENTENCE_LEVELS="${TARGUM_SENTENCE_LEVELS:-$HOME/.targum/sentence-difficulty/sentence-levels.json}"
if [ -f "$SENTENCE_LEVELS" ]; then
  scp -q "$SENTENCE_LEVELS" "$HOST:/tmp/sentence-levels.json"
else
  echo "no sentence levels at $SENTENCE_LEVELS — suggestions will not point into a text" >&2
fi
# Hebrew's household words (targum-internal#784), made on this machine by
# scripts/everyday_words.py and kept out of the repository. Optional: a box without them
# offers the commonest words alone in "Words you may already know".
EVERYDAY="${TARGUM_EVERYDAY:-$HOME/.targum/everyday.json}"
if [ -f "$EVERYDAY" ]; then
  scp -q "$EVERYDAY" "$HOST:/tmp/everyday.json"
fi
# targum's own root lexicons (targum-internal#593, #596): each word's root, pattern and
# whether it is borrowed, written on this machine by scripts/build_roots.py and private
# for the same reason as the catalogue. The service reads /etc/targum/roots-<language>.json
# (annotate/root_card.py); the rebuild below draws them into every reader. Optional: a box
# without them shows a noun no root, as it did before. `deploy/roots.pin` names the file
# each language ships, so moving a lexicon on is a reviewed change (targum-internal#592);
# a language it does not name ships ~/.targum/roots-<language>.json, and TARGUM_ROOTS_HE /
# TARGUM_ROOTS_RU name a file outright.
pinned_roots() {
  local named
  named="$(awk -v want="$1" '$1 == want { print $2 }' "$ROOT/deploy/roots.pin" 2>/dev/null | tail -1 || true)"
  echo "$HOME/.targum/${named:-roots-$1.json}"
}
ROOTS_HE="${TARGUM_ROOTS_HE:-$(pinned_roots he)}"
ROOTS_RU="${TARGUM_ROOTS_RU:-$(pinned_roots ru)}"
ssh "${SSH_OPTS[@]}" "$HOST" "rm -f /tmp/roots-he.json /tmp/roots-ru.json"
for held in "he:$ROOTS_HE" "ru:$ROOTS_RU"; do
  language="${held%%:*}"
  file="${held#*:}"
  if [ -f "$file" ]; then
    echo "root lexicon ($language): $(basename "$(readlink -f "$file")")"
    scp -q "$file" "$HOST:/tmp/roots-$language.json"
  else
    echo "no root lexicon at $file — cards keep the roots they had in $language" >&2
  fi
done
# Published translations held as files of verses (ingest/fetch/published.py) — the 1875
# Russian Torah is the first — are content in the same way, and optional the same way: a
# box without them builds every text as before, with only those renderings missing.
PUBLISHED="${TARGUM_PUBLISHED:-$HOME/.targum/published}"
ssh "${SSH_OPTS[@]}" "$HOST" "rm -rf /tmp/targum-published && mkdir -p /tmp/targum-published"
if compgen -G "$PUBLISHED/*.json" >/dev/null; then
  scp -q "$PUBLISHED"/*.json "$HOST:/tmp/targum-published/"
fi
# The unit too. provision.sh installs it once, on a fresh box, and nothing carried it
# after that: a limit raised here stayed raised here.
scp -q deploy/targum.service "$HOST:/tmp/targum.service"
# And the two timers beside it: the nightly backup (targum-internal#16) and the health
# watch (#20). Both inert until targum.env names somebody to tell and somewhere to send.
ssh "${SSH_OPTS[@]}" "$HOST" "rm -rf /tmp/targum-units && mkdir -p /tmp/targum-units"
scp -q deploy/targum-backup.service deploy/targum-backup.timer \
  deploy/targum-health.service deploy/targum-health.timer \
  deploy/targum-visits.service deploy/targum-visits.timer \
  deploy/targum-weekly-watch.service deploy/targum-weekly-watch.timer \
  deploy/targum-subscriptions.service deploy/targum-subscriptions.timer \
  deploy/targum-subscriptions-mail.service deploy/targum-subscriptions-mail.timer \
  deploy/targum-tables.service deploy/targum-tables.timer \
  deploy/targum-difficulty.service deploy/targum-difficulty.timer \
  deploy/targum-finds-youtube.service deploy/targum-finds-youtube.timer \
  deploy/targum-finds-podcasts.service deploy/targum-finds-podcasts.timer \
  deploy/targum-finds-web.service deploy/targum-finds-web.timer "$HOST:/tmp/targum-units/"
# The library's cover pictures, drawn on this machine by `targum thumbs` and served from
# beside the shelf. Content, like the catalogue, and nothing carried them: they went over
# by hand on 2026-10-08. Read from the main checkout's targum-out by default, so a deploy
# from a worktree, which has no targum-out of its own, still carries them; skipped when
# there are none. Never --delete: the box draws a cover for every upload, named
# <home>-<name>.webp. So does this machine, for its own uploads, and those stay behind:
# only the library's pictures (a row's, or a chapter's) go, because a laptop upload under
# the same <home>-<name> would replace the box's, picture and line. `targum thumbs
# --for-box` names what stays. Dotfiles and partial writes stay behind too (a cover is
# written as .<name>.part and renamed).
#
# Everything on the box side runs as the service account, never as root: the folder is
# targum's, so anything in it, a symlink included, may have been put there by the
# service, and root following one writes wherever it points (targum-internal#512). The
# receiving rsync is started as targum (--rsync-path), so the files arrive as targum's and
# no chown is needed after; macOS rsync has no --chown, and a root chown -R over a
# folder the service writes was the same hole.
#
# sources.json says where each picture came from, and both machines write it: this one
# for the library, the box for every upload cover it draws. So it is merged rather than
# copied: this machine's library lines win, and the box keeps every line only it has. The
# merge takes the lock the box's own writers take (thumbs.record), so a cover drawn there
# during a deploy keeps its line.
#
# Before anything goes, the count of library rows with no picture at all, only the letter
# tile (targum-internal#429): a row filed after the last drawing shows up here rather than
# on the shelf. Read by this tree's own catalogue, which is the one being shipped.
COMMON_GIT="$(git rev-parse --path-format=absolute --git-common-dir 2>/dev/null || echo "$ROOT/.git")"
MAIN_CHECKOUT="$(dirname "$COMMON_GIT")"
THUMBS="${TARGUM_THUMBS:-$MAIN_CHECKOUT/targum-out/thumbs}"
REMOTE_THUMBS="${TARGUM_REMOTE_THUMBS:-/var/lib/targum/targums/thumbs}"
THUMBS_CLI="${TARGUM_THUMBS_CLI:-uv run targum thumbs}"
MERGE_SOURCES='import fcntl, json, os, sys
path = sys.argv[1]
mine = json.load(sys.stdin)
# No name here is followed if it is a symlink (targum-internal#512): run as targum it
# could only reach what targum can, and refused it cannot reach anything.
NOFOLLOW = os.O_NOFOLLOW | os.O_CLOEXEC
lock = os.open(os.path.join(os.path.dirname(path), ".sources.json.lock"),
               os.O_WRONLY | os.O_CREAT | os.O_APPEND | NOFOLLOW, 0o644)
fcntl.flock(lock, fcntl.LOCK_EX)
try:
    with os.fdopen(os.open(path, os.O_RDONLY | NOFOLLOW), encoding="utf-8") as held:
        kept = json.load(held)
except (FileNotFoundError, ValueError):
    kept = {}
kept.update(mine)
part = path + ".part"
try:
    os.unlink(part)
except FileNotFoundError:
    pass
with os.fdopen(os.open(part, os.O_WRONLY | os.O_CREAT | os.O_EXCL | NOFOLLOW, 0o644),
               "w", encoding="utf-8") as out:
    out.write(json.dumps(kept, ensure_ascii=False, indent=1, sort_keys=True) + "\n")
os.replace(part, path)'
# The box side, as the service account. root on the far end hands the command to it.
AS_TARGUM="runuser -u targum --"
if [ -d "$THUMBS" ]; then
  # shellcheck disable=SC2086 # the command is separate words on purpose
  BARE="$($THUMBS_CLI --dry-run --no-fetch --out "$(dirname "$THUMBS")" 2>/dev/null \
    | grep -E '^[0-9]+ rows? without a picture$' || true)"
  echo "   ${BARE:-the rows without a picture could not be counted}"
  CARRIED="$(mktemp -d)"
  # shellcheck disable=SC2086
  if ! $THUMBS_CLI --for-box "$CARRIED" --out "$(dirname "$THUMBS")" >/dev/null 2>&1; then
    # Nothing to say which pictures are the library's: carry none of them rather than
    # risk a laptop upload over a box one.
    echo "   the library's pictures could not be told apart; covers not carried" >&2
    rm -rf "$CARRIED"
    CARRIED=""
  fi
  if [ -n "$CARRIED" ]; then
    ssh "${SSH_OPTS[@]}" "$HOST" "$AS_TARGUM mkdir -p '$REMOTE_THUMBS'"
    # rsync's own ssh, kept talking like every other one here.
    RSYNC_RSH="$(printf '%q ' ssh "${SSH_OPTS[@]}")" rsync -a -q --delay-updates \
      --rsync-path="$AS_TARGUM rsync" \
      --exclude='.*' --exclude='*.part' --exclude='*.tmp' --exclude='*~' \
      --exclude='/sources.json' --exclude-from="$CARRIED/exclude" \
      "$THUMBS/" "$HOST:$REMOTE_THUMBS/"
    ssh "${SSH_OPTS[@]}" "$HOST" "$AS_TARGUM python3 -c '$MERGE_SOURCES' '$REMOTE_THUMBS/sources.json'" \
      < "$CARRIED/sources.json"
    SHIPPED=$(( $(find "$THUMBS" -type f -name '*.webp' | wc -l) - $(wc -l < "$CARRIED/exclude") ))
    rm -rf "$CARRIED"
    echo "   $SHIPPED covers"
  fi
fi

# The keys, over the connection's own stdin rather than scp: nothing holding them is
# written anywhere on either machine but the file itself. No single quotes inside MERGE:
# it travels inside a pair of them. Each name's old line goes and the vault's comes in;
# every other line of the file stays as it was, and so do its owner and mode, because the
# file is rewritten in place rather than replaced. Before the restart below, which is
# what makes the service read it.
MERGE='new=$(cat)
names=$(printf "%s\n" "$new" | cut -d= -f1 | paste -sd"|" -)
kept=$(grep -vE "^($names)=" /etc/targum/targum.env || true)
printf "%s\n%s\n" "$kept" "$new" > /etc/targum/targum.env'
printf '%s\n' "$SECRETS" | ssh "${SSH_OPTS[@]}" "$HOST" "bash -euo pipefail -c '$MERGE'"
unset SECRETS

ssh "${SSH_OPTS[@]}" "$HOST" "bash -euo pipefail -s" <<EOF
  # Before the wheel goes in, not after: a deploy that cannot finish must not start.
  # This sat below the install until 2026-10-22, so a refused deploy had already
  # replaced the tool under the running rebuild. The laptop asks the same before it sends
  # anything (== ship ==); this is the second look, for a deploy started in between, and
  # it comes before the database copy and the install.
  if systemctl is-active --quiet targum-deploy.service; then
    echo "   a deploy is already running on this box (targum-deploy.service)." >&2
    echo "   Its rebuild may be hours. Wait for it, or stop it, then deploy again:" >&2
    echo "     journalctl -u targum-deploy -f" >&2
    exit 1
  fi

  # The database, copied before anything is installed, so stepping back is a restore of
  # this file rather than of last night's (targum-internal#482). As the service account,
  # through systemd like every targum command here, so the copy is targum's own and no
  # root-owned file lands beside the live one. SQLite's .backup, a consistent snapshot
  # through the backup API while the service keeps writing, never a plain cp. Then the
  # copy is checked, opened immutable so the check itself writes no -wal or -shm beside
  # it, and anything but "ok" stops the deploy here, before the install. Named
  # targum.db.before-<sha12>-<utc>, which the nightly sweep's targum-*.db never matches,
  # so the nightly fourteen are untouched; these are pruned to the last ten here. A box
  # with no database yet (a fresh one) has nothing to copy and says so.
  if [ -f /var/lib/targum/targum.db ]; then
    BEFORE=/var/lib/targum/backups/targum.db.before-${KEEP_AS}-${STAMP}
    systemd-run --quiet --wait --pipe --collect --uid=targum --gid=targum \
      /usr/bin/mkdir -p /var/lib/targum/backups
    # UMask=0077: the copy holds reader data, so it is 0600 targum, not the 0644 the
    # default umask gave every copy until targum-internal#514.
    if ! systemd-run --quiet --wait --pipe --collect -p UMask=0077 --uid=targum --gid=targum \
        /usr/bin/sqlite3 /var/lib/targum/targum.db ".backup '\$BEFORE'"; then
      echo "   the database could not be copied before this deploy; nothing was installed." >&2
      exit 1
    fi
    CHECKED="\$(systemd-run --quiet --wait --pipe --collect --uid=targum --gid=targum \
      /usr/bin/sqlite3 "file:\$BEFORE?immutable=1" "pragma integrity_check;" 2>&1 || true)"
    if [ "\$CHECKED" != "ok" ]; then
      echo "   the database copy before this deploy did not check out; nothing was installed." >&2
      echo "   integrity_check said: \$(printf '%s' "\$CHECKED" | head -5)" >&2
      echo "   the copy is kept to look at: \$BEFORE" >&2
      exit 1
    fi
    echo "   database copied and checked: \$BEFORE"
    # The prune as targum too: root removes nothing inside the service account's tree.
    systemd-run --quiet --wait --pipe --collect --expand-environment=no --uid=targum --gid=targum \
      /bin/bash -c \
      "ls -1t /var/lib/targum/backups/ \
        | grep -E '^targum\.db\.before-[0-9a-f]{12}(-dirty)?-[0-9]{8}T[0-9]{6}Z\\\$' \
        | tail -n +11 | sed 's|^|/var/lib/targum/backups/|' | xargs -r rm -f --"
  else
    echo "   no database at /var/lib/targum/targum.db yet; nothing to copy"
  fi

  # Installed as the service account so the tool and its virtualenv are owned by the
  # user that runs it. --force because the version usually has not changed.
  # The covers extra is Pillow, which shrinks a drawn cover to the 320px tile that is
  # actually served. Installed whether or not there is a key for it: without Pillow
  # the app refuses to draw rather than keeping a 2.5 MB original, so a key added
  # later would otherwise need a redeploy to become useful.
  #
  # No backticks in here, in comments included: this heredoc is unquoted, so the
  # shell runs whatever they hold. The word covers was being run as a command on
  # every deploy.
  # The launcher lands in targum's own bin; root then points /usr/local/bin at it,
  # because the service user cannot write to /usr/local/bin and should not be able to.
  #
  # Torch from PyTorch's own CPU index rather than PyPI, where the Linux wheel is the
  # CUDA build and brings 4.9 GB of driver libraries to a box with no GPU. The index
  # is added beside PyPI, not in front of it: on its own it also carries old copies of
  # requests and friends, and uv's default of trusting the first index that has a
  # package would pin them there. Best match across both leaves every other package
  # exactly where PyPI put it and changes torch alone, from 2.14.0 to 2.14.0+cpu,
  # with the nvidia-*, cuda-* and triton packages gone: checked by resolving the same
  # extras for x86_64 Linux both ways and diffing (targum-internal#93).
  # The tool is the service account's, all of it, before the account is asked to replace
  # it. Any targum command run as root on the box, a --help included, imports the
  # package and leaves root-owned __pycache__ directories inside the environment, which
  # the account then cannot remove: the install stops at "failed to remove directory
  # .../tools/targum/lib: Permission denied", after it has begun taking the old
  # environment apart (2026-09-29). Nothing on a fresh box, where there is no tool yet.
  #
  # A repair, not a hand-over: only what is not targum's already is touched, and each
  # name is changed itself, never what it points at. The tree is the service account's,
  # so a symlink in it may have been put there by the service, and root following one
  # changes the owner of whatever it names, /etc/targum included; find does not descend
  # through a symlink and chown -h does not follow one (targum-internal#513). The
  # account owns every directory above the tool too, so it could swap one of them for a
  # symlink to /etc and the path would lead there: the directory is entered with cd -P
  # and its real path compared before anything is walked, and the deploy stops if it is
  # anywhere else. execdir changes each name from inside its own directory, so no path
  # is resolved again after find has seen it. Nothing here is written as root: the
  # install below is the account's own, run from / because root's home is closed to it.
  if cd -P /srv/targum/.local/share/uv/tools/targum 2>/dev/null; then
    if [ "\$(pwd -P)" != /srv/targum/.local/share/uv/tools/targum ]; then
      echo "   /srv/targum/.local/share/uv/tools/targum is reached through a symlink; nothing was installed." >&2
      exit 1
    fi
    find . ! -user targum -execdir chown -h targum:targum {} +
  fi
  cd /
  runuser -u targum -- env HOME=/srv/targum UV_TOOL_BIN_DIR=/srv/targum/.local/bin \
    /usr/local/bin/uv tool install --force "${REMOTE_WHEEL}[${REMOTE_EXTRAS}]" \
      --constraints "${REMOTE_CONSTRAINTS}" \
      --index https://download.pytorch.org/whl/cpu --index-strategy unsafe-best-match \
      >/dev/null
  ln -sfn /srv/targum/.local/bin/targum /usr/local/bin/targum
  # The wheel that just went in, kept with the constraints it went in with and the
  # extras, so deploy/rollback.sh can put it back without building anything on a laptop
  # (targum-internal#482). Under /var/lib/targum-deploy, root's all the way down, and
  # never under /var/lib/targum: the service account owns that directory, so it could
  # rename a root-owned child and put a symlink in its place, and root's prune, install
  # and append would then follow it anywhere. Readable by everyone, so the service
  # account can read a wheel for rollback.sh's install, and writable by root alone.
  # Kept only once the install has succeeded, so every directory here is a wheel that
  # installed. The last five are kept, by when each last went in; a rollback touches the
  # one it uses, so it is not the next one pruned. The prune lists real directories
  # only (find -type d never follows a link) and removes them by name.
  DEPLOYS=/var/lib/targum-deploy
  if [ -L "\$DEPLOYS" ] || [ -L "\$DEPLOYS/wheels" ]; then
    echo "   \$DEPLOYS or its wheels is a symlink; refusing to write through it." >&2
    exit 1
  fi
  install -d -o root -g root -m 0755 "\$DEPLOYS" "\$DEPLOYS/wheels"
  KEPT=\$DEPLOYS/wheels/${KEEP_AS}
  install -d -o root -g root -m 0755 "\$KEPT"
  rm -f "\$KEPT"/*.whl
  install -o root -g root -m 0644 "${REMOTE_WHEEL}" "${REMOTE_CONSTRAINTS}" "\$KEPT/"
  printf '%s\n' "${REMOTE_EXTRAS}" > "\$KEPT/extras"
  chmod 0644 "\$KEPT/extras"
  touch "\$KEPT"
  find "\$DEPLOYS/wheels" -mindepth 1 -maxdepth 1 -type d -printf '%T@ %p\n' \
    | sort -rn | tail -n +6 | cut -d' ' -f2- | xargs -r rm -rf --
  rm -f "${REMOTE_WHEEL}" "${REMOTE_CONSTRAINTS}"
  # Who shipped what, when: one line per deploy, appended and never rewritten, so
  # "what was running at three" has an answer that is not a guess from timestamps.
  # rollback.sh appends to the same file. Root's, beside the wheels, for the same reason.
  printf '%s %s %s\n' "${STAMP}" "${SHA}" "${WHO}" >> "\$DEPLOYS/deploys.log"
  # The directory too: it was root-only, which systemd never minded — it reads the
  # secrets as root — and the service, which reads the catalogue as targum, could not
  # reach into it. The library was empty for the length of one deploy.
  install -d -o root -g targum -m 0750 /etc/targum
  # The catalogue being replaced, kept beside it as catalogue.json.prev so rollback.sh
  # can offer it back: a catalogue change ships with the code, and stepping the code back
  # alone can leave rows pointing at things the older code does not know. Only when the
  # new one differs, or a second deploy of the same catalogue would overwrite the copy
  # worth having with a copy of itself.
  if [ -f /etc/targum/catalogue.json ] && ! cmp -s /tmp/catalogue.json /etc/targum/catalogue.json; then
    # Not cp -p: the copy's time is when it was replaced, which is what rollback.sh shows.
    install -o root -g targum -m 0640 /etc/targum/catalogue.json /etc/targum/catalogue.json.prev
  fi
  install -o root -g targum -m 0640 /tmp/catalogue.json /etc/targum/catalogue.json
  rm -f /tmp/catalogue.json
  if [ -f /tmp/sources.json ]; then
    install -o root -g targum -m 0640 /tmp/sources.json /etc/targum/sources.json
    rm -f /tmp/sources.json
  fi
  if [ -f /tmp/everyday.json ]; then
    install -o root -g targum -m 0640 /tmp/everyday.json /etc/targum/everyday.json
    rm -f /tmp/everyday.json
  fi
  if [ -f /tmp/sentence-levels.json ]; then
    install -o root -g targum -m 0640 /tmp/sentence-levels.json /etc/targum/sentence-levels.json
    rm -f /tmp/sentence-levels.json
  fi
  for language in he ru; do
    if [ -f /tmp/roots-\$language.json ]; then
      install -o root -g targum -m 0640 /tmp/roots-\$language.json /etc/targum/roots-\$language.json
      rm -f /tmp/roots-\$language.json
    fi
  done
  install -d -o root -g targum -m 0750 /etc/targum/published
  for held in /tmp/targum-published/*.json; do
    [ -e "\$held" ] || continue
    install -o root -g targum -m 0640 "\$held" /etc/targum/published/
  done
  rm -rf /tmp/targum-published

  install -o root -g root -m 0644 /tmp/targum.service /etc/systemd/system/targum.service
  rm -f /tmp/targum.service
  systemctl daemon-reload

  # The nightly backup and the health watch, as timers that travel with every deploy.
  # Neither does anything new until targum.env is filled in: the backup keeps its copies
  # on this disk as the cron line did, and the watch says it is not configured. The cron
  # line goes only after the timer that replaces it is enabled, so there is no night
  # with neither and no night with both. The .bak copy beside it is ignored by cron,
  # which skips any name with a dot in it.
  # And the subscriptions' poll (design.md §12, 2026-10-09): every half hour it writes what
  # each live subscription's source put out; the server gets a channel's or a podcast's
  # new item ready inside its cap. With no subscriptions it looks at nothing. And once a
  # day, the one mail with everything new.
  # And the language tables' nightly sweep (targum-internal#587): it counts the public
  # texts nobody has counted yet into corpus.db, runs no model and spends nothing.
  # And the nightly YouTube finds (targum-internal#620): off until TARGUM_FINDS_YOUTUBE=1
  # is in targum.env, and then inside its own caps and the discovery budget.
  # And the nightly podcast finds (targum-internal#621): off until
  # TARGUM_FINDS_PODCASTS=1, and then at most 30 whisper samples a day inside the budget.
  # And the nightly open-web finds (targum-internal#622): off until TARGUM_FINDS_WEB=1,
  # and then at most \$1 of Anthropic web search a night inside the budget. The same unit
  # reads Hebrew Wikipedia and Wikivoyage first, free, once TARGUM_FINDS_WIKI=1.
  for unit in targum-backup.service targum-backup.timer targum-health.service targum-health.timer targum-visits.service targum-visits.timer targum-weekly-watch.service targum-weekly-watch.timer targum-subscriptions.service targum-subscriptions.timer targum-subscriptions-mail.service targum-subscriptions-mail.timer targum-tables.service targum-tables.timer targum-difficulty.service targum-difficulty.timer targum-finds-youtube.service targum-finds-youtube.timer targum-finds-podcasts.service targum-finds-podcasts.timer targum-finds-web.service targum-finds-web.timer; do
    install -o root -g root -m 0644 /tmp/targum-units/\$unit /etc/systemd/system/\$unit
  done
  rm -rf /tmp/targum-units
  systemctl daemon-reload
  systemctl enable --now --quiet targum-backup.timer targum-health.timer targum-visits.timer targum-weekly-watch.timer targum-subscriptions.timer targum-subscriptions-mail.timer targum-tables.timer targum-difficulty.timer targum-finds-youtube.timer targum-finds-podcasts.timer targum-finds-web.timer
  rm -f /etc/cron.d/targum-backup
  # The two tools the off-box copy needs: age seals a copy to a public key, rclone carries
  # it. Installed when missing and never fatal here, because the backup names whichever is
  # absent the first night it is switched on.
  if ! command -v age >/dev/null; then
    DEBIAN_FRONTEND=noninteractive apt-get install -y -q --no-install-recommends age \
      >/dev/null 2>&1 || echo "   could not install age; the backup will say so" >&2
  fi
  # rclone comes from rclone.org, pinned and checked, not from Ubuntu's archive: 26.04 ships
  # 1.60, which speaks B2's API version 1, and Backblaze refuses that on a new account ("not
  # currently supported on API version number 1") — the first off-box copy never left
  # (2026-09-28, targum-internal#16). Replaced whenever the installed one is not this one.
  RCLONE_VERSION=1.75.1
  RCLONE_SHA256=09c9f7606ed9e31eecc1eec26a89992cf2931a8d2d1a5f0ae2bb1c11630ffb15
  if ! rclone version 2>/dev/null | head -1 | grep -qx "rclone v\$RCLONE_VERSION"; then
    deb="\$(mktemp --suffix=.deb)"
    if curl -fsSL -o "\$deb" "https://downloads.rclone.org/v\$RCLONE_VERSION/rclone-v\$RCLONE_VERSION-linux-amd64.deb" \
      && echo "\$RCLONE_SHA256  \$deb" | sha256sum -c --quiet - \
      && DEBIAN_FRONTEND=noninteractive apt-get install -y -q "\$deb" >/dev/null 2>&1; then
      echo "   rclone \$RCLONE_VERSION"
    else
      echo "   could not install rclone \$RCLONE_VERSION; the backup will say so" >&2
    fi
    rm -f "\$deb"
  fi

  # Every reader carries the stylesheet and the script it was written with, baked in, so
  # the ones already on the shelves keep the old ones until they are written again. This
  # rewrites every targum in every home from the artifacts beside it: nothing is fetched,
  # nothing is spent, and no key is needed. As the service account, or the files come out
  # owned by root in a directory owned by targum and the next chapter cannot be written.
  # Through systemd, with the service's environment: the rebuild fills each reader's
  # meanings from the shared cache, and without TARGUM_CACHE_DIR it looked in an empty
  # one and filled nothing — silently, which is how it went unnoticed for a deploy.
  # --words: a text whose words were worked out by an older annotator has them worked
  # out again, on the box, before its page is written. Free, and nothing at all when
  # the annotator has not changed — the name is compared without loading a model.
  # --gloss: and the meanings that re-annotation left unbought are bought, here, with
  # the box's key. Nothing when nothing moved; a few dollars once when an annotator
  # starts filing words under keys nobody has paid for, which oshb/2 did — 92 of 200
  # rows of Judges opened on "look it up" for a day because this line did not say it.
  #
  # The rebuild, the seed and the restart as one transient unit that this shell starts
  # and does not wait on. They ran here in turn, each under its own systemd-run --wait,
  # with this shell holding the connection open through all of it — and an annotator
  # rename is two hours of nothing said on a box with no GPU, which is longer than the
  # path from the laptop to the box tolerates. The failure that made was the worst shape
  # available: the rebuild, a unit owned by PID 1 already, finished every text
  # regardless; what died with this shell was the seed and the restart after it, so the
  # expensive work succeeded, the deploy reported 255, and the box went on serving the
  # old process (targum-internal#177). Past this line nothing on the box needs the
  # laptop: the unit runs to its end or fails on its own, what it says goes to the
  # journal under its name rather than onto a connection that may be gone, and the
  # laptop asks after it below. The two inner units keep the service's user and
  # environment, as before; the outer one is root, because the restart is.
  #
  # Named, so the laptop has something to ask about, and so a second deploy started
  # during a rebuild is refused rather than running two rebuilds over one shelf. Not
  # --collect: that forgets a failed unit the moment it fails, and the laptop would read
  # the absence as a finish. The last deploy's failed state is cleared here instead, its
  # journal having been read by whoever ran it.
  #
  # The refusal used to happen at the systemd-run below, which is far too late: the wheel
  # had already been installed by then, so the second deploy shipped its code and lost
  # its rebuild and its seed — and if it carried catalogue changes, the shelf on the box
  # never learned about them. Silently, because the failure was inside a heredoc whose
  # output nobody reads when the line above it said the wheel went in
  # (targum-internal#295). Checked at the top of this block instead, where refusing
  # costs nothing that has not already been undone.
  systemctl reset-failed targum-deploy.service 2>/dev/null || true
  systemd-run --quiet --unit=targum-deploy \
    --description="targum deploy: rebuild, seed, restart" \
    /bin/bash -euo pipefail -c '
      # Live first. This restart used to sit at the end, behind the rebuild, so the
      # wheel was installed, the deploy said it had shipped, and the box went on serving
      # the old process for as long as the rebuild took — an hour on 2026-09-16, and two
      # when an annotator rename makes it re-annotate everything. A deploy whose code
      # does not reach a reader for two hours is not a deploy (targum-internal#295).
      #
      # Inside the unit and not on the connection above it, which is where the first
      # attempt at this put it: everything past this point has to survive the laptop
      # going away, which is the whole reason the unit exists (targum-internal#177), and
      # a restart on the connection is one a dropped connection loses.
      #
      # Safe here because the rebuild writes reader pages and never code: the new
      # process serves the old shelf until each text is rewritten under it, which is
      # what every reader sees mid-rebuild anyway.
      #
      # The stop drains: the old process finishes the builds and chat turns it is
      # running, up to ten minutes, and serves meanwhile (serve.Stopping). An idle box
      # restarts in seconds; a busy one holds this line until its readers are answered.
      systemctl restart targum

      # The weights the tree expects, before the rebuild that expects them. The menaked
      # points modern Hebrew since targum#109, and a box without its 1.2 GB compares
      # Nakdimon with Nakdimon and re-points nothing, quietly, so a deploy would report
      # done with every modern reader still on the old pointing. Already downloaded is
      # a one-line no-op; inside the unit, because the wheel it comes with was only
      # installed above and the fetch is minutes the laptop need not hold a line for.
      systemd-run --quiet --wait --pipe --collect --uid=targum --gid=targum \
        --setenv=HOME=/srv/targum -p EnvironmentFile=/etc/targum/targum.env \
        /usr/local/bin/targum models fetch menaked

      # OpenRussian'"'"'s tables, for a Russian card'"'"'s aspect partners and moving stress
      # (targum-internal#259). Looked up at render; a box without them renders none.
      systemd-run --quiet --wait --pipe --collect --uid=targum --gid=targum \
        --setenv=HOME=/srv/targum -p EnvironmentFile=/etc/targum/targum.env \
        /usr/local/bin/targum models fetch openrussian

      # Morphalou 3.1, 38 MB (targum-internal#678): a French word'"'"'s forms for its
      # difficulty, and how it is said behind TARGUM_FRENCH_IPA. Looked up at render, so
      # a fresh or restored box without it measures and says less, quietly; until this
      # line it had it only if somebody fetched it by hand. Optional like the Klein
      # glosses below, so an ORTOLANG that cannot be reached warns and the deploy goes on.
      systemd-run --quiet --wait --pipe --collect --uid=targum --gid=targum \
        --setenv=HOME=/srv/targum -p EnvironmentFile=/etc/targum/targum.env \
        /usr/local/bin/targum models fetch morphalou \
        || echo "   Morphalou not fetched; French is read without it until the next deploy" >&2

      # The Russian reader'"'"'s lemmatizer, 4 MB (targum-internal#310, switched on by David
      # on 2026-09-27): spaCy'"'"'s model came with the russian extra above, and this is the
      # one file it fetches for itself. Here rather than at the first Russian build, so a
      # reader never waits on it. With it, Russian is read on the box for nothing instead
      # of bought per sentence, and the rebuild below re-reads every Russian text once.
      systemd-run --quiet --wait --pipe --collect --uid=targum --gid=targum \
        --setenv=HOME=/srv/targum -p EnvironmentFile=/etc/targum/targum.env \
        /usr/local/bin/targum models fetch ru

      # LaBSE, for a catalogue row whose published translation is matched to the source
      # sentence by sentence. The box never had it, so every such row failed at the press
      # with "Alignment needs the embedding model, which is not installed". No extra is
      # needed since 2026-09-18 (transformers reads it, mapped from the file rather than
      # loaded), and its 1.9 GB come down here rather than in the middle of a build.
      systemd-run --quiet --wait --pipe --collect --uid=targum --gid=targum \
        --setenv=HOME=/srv/targum -p EnvironmentFile=/etc/targum/targum.env \
        /usr/local/bin/targum models fetch embeddings

      # Klein'"'"'s brief glosses for the Tanakh (design.md §12, 2026-12-01: only Orthodox
      # Jewish sources), beside the books the box already has, before the rebuild that
      # writes them into glossaries. The first time it asks Sefaria for some six thousand
      # spellings, resumably; after that it is a no-op. It also removes STEP Bible'"'"'s old
      # file. Optional by design: a card without it says Strong'"'"'s, so a Sefaria that
      # cannot be reached warns and the rebuild goes on.
      systemd-run --quiet --wait --pipe --collect --uid=targum --gid=targum \
        --setenv=HOME=/srv/targum -p EnvironmentFile=/etc/targum/targum.env \
        /usr/local/bin/targum models fetch scripture \
        || echo "   Klein glosses not fetched; cards keep Strong'"'"'s until the next deploy" >&2

      # Each built copy of a Sefaria text brought into line with the catalogue just
      # placed (targum-internal#774): its published English fetched again and paired by
      # numbering where the catalogue names a different one, and taken away where it names
      # none. Before the rebuild, because the rebuild writes each page with the credit the
      # catalogue gives, and a copy still holding the old English would show it under the
      # new name, or with no credit at all. Free, no model is asked anything, and every
      # copy already in line is left as it is. A Sefaria that cannot be reached leaves a
      # copy as it was and says so, and the rebuild goes on.
      systemd-run --quiet --wait --pipe --collect --uid=targum --gid=targum \
        --setenv=HOME=/srv/targum -p EnvironmentFile=/etc/targum/targum.env \
        /usr/local/bin/targum english --out /var/lib/targum/targums \
        || echo "   the English refresh stopped; copies keep their English until the next deploy" >&2

      systemd-run --quiet --wait --pipe --collect --uid=targum --gid=targum \
        --setenv=HOME=/srv/targum -p EnvironmentFile=/etc/targum/targum.env \
        /usr/local/bin/targum rebuild --words --gloss --out /var/lib/targum/targums

      # The shared texts a reader with nothing is handed first. Published translations,
      # so nothing is spent; every stage is cached, so after the first time this is a
      # rewrite.
      systemd-run --quiet --wait --pipe --collect --uid=targum --gid=targum \
        --setenv=HOME=/srv/targum -p EnvironmentFile=/etc/targum/targum.env \
        /usr/local/bin/targum seed --out /var/lib/targum/targums

      # The index the library measures an unbuilt row against, so the Words-you-know
      # column says something for a text this reader has not opened (targum-internal#293).
      # The server reads it beside the catalogue and nowhere else, and nothing wrote it
      # there: the command existed and the box never ran it, so every row a reader had
      # not built said nothing. Written after the rebuild and the seed, from the
      # annotations they leave on the shelf, so it is as wide as the box is. It annotates
      # nothing and buys nothing. The service account cannot write to /etc/targum, so it
      # writes under /var/lib/targum and root puts it in place: read as targum and
      # written as root, because the file is targum'"'"'s in targum'"'"'s folder, and root
      # opening it by name would follow a symlink planted there and copy whatever it
      # points at into /etc/targum, readable by the service (targum-internal#512). Read
      # as targum it carries only what targum could read already. The .part sits in
      # /etc/targum, which only root writes, and is renamed into place. Not fatal: an
      # index that could not be written leaves the old one, or none, which is what the
      # page drew before.
      if systemd-run --quiet --wait --pipe --collect --uid=targum --gid=targum \
          --setenv=HOME=/srv/targum -p EnvironmentFile=/etc/targum/targum.env \
          /usr/local/bin/targum catalogue-lemmas --out /var/lib/targum/targums \
            --write /var/lib/targum/catalogue-lemmas.json; then
        if ! { runuser -u targum -- cat /var/lib/targum/catalogue-lemmas.json \
                 > /etc/targum/.lemmas.json.part \
               && chown root:targum /etc/targum/.lemmas.json.part \
               && chmod 0640 /etc/targum/.lemmas.json.part \
               && mv -f /etc/targum/.lemmas.json.part /etc/targum/lemmas.json; }; then
          rm -f /etc/targum/.lemmas.json.part
          echo "   the catalogue lemma index could not be put in place; the library keeps the one it had" >&2
        fi
      else
        echo "   the catalogue lemma index was not written; the library keeps the one it had" >&2
      fi

      # The web finds scorer map (targum-internal#619): each word form on the public
      # shelf with the lemma DICTA gave it most often, read through tables.public_text
      # so no reader import enters it. Built from the annotations the rebuild and the
      # seed leave, checked before it is put in place, and put there by root the way the
      # index above is, for the same reasons. It reads files only. Then the calibration
      # against DICTA on the same shelf, which the back office shows. Neither is fatal:
      # a map that was not written or failed its check leaves the old one, or none, and
      # a box with none pools no finds. Each language is checked on its own
      # (targum-internal#629): --drop-short leaves out one whose shelf is too thin, said
      # in a line, so a thin Russian shelf costs Russian alone and Hebrew still ships.
      if systemd-run --quiet --wait --pipe --collect --uid=targum --gid=targum \
          --setenv=HOME=/srv/targum -p EnvironmentFile=/etc/targum/targum.env \
          /usr/local/bin/targum finds forms --library /var/lib/targum/targums \
            --write /var/lib/targum/forms.json --drop-short \
        && systemd-run --quiet --wait --pipe --collect --uid=targum --gid=targum \
          --setenv=HOME=/srv/targum -p EnvironmentFile=/etc/targum/targum.env \
          /usr/local/bin/targum finds forms --check /var/lib/targum/forms.json; then
        if ! { runuser -u targum -- cat /var/lib/targum/forms.json \
                 > /etc/targum/.forms.json.part \
               && chown root:targum /etc/targum/.forms.json.part \
               && chmod 0640 /etc/targum/.forms.json.part \
               && mv -f /etc/targum/.forms.json.part /etc/targum/forms.json; }; then
          rm -f /etc/targum/.forms.json.part
          echo "   the finds map could not be put in place; finds keep the one they had" >&2
        fi
        # One calibration per pooled language, each against its own annotator: DICTA
        # for Hebrew, ru-local for Russian (targum-internal#629), and only for a language
        # the map holds in full. The back office shows the last of each.
        for finds_language in he ru; do
          if ! systemd-run --quiet --wait --pipe --collect --uid=targum --gid=targum \
              --setenv=HOME=/srv/targum -p EnvironmentFile=/etc/targum/targum.env \
              /usr/local/bin/targum finds forms --check /var/lib/targum/forms.json \
                --language "\$finds_language"; then
            echo "   the \$finds_language finds map was left out or is short on this box; \$finds_language pools no finds and is not calibrated" >&2
            continue
          fi
          systemd-run --quiet --wait --pipe --collect --uid=targum --gid=targum \
            --setenv=HOME=/srv/targum -p EnvironmentFile=/etc/targum/targum.env \
            /usr/local/bin/targum finds calibrate --library /var/lib/targum/targums \
              --language "\$finds_language" --store /var/lib/targum/targum.db \
            || echo "   the \$finds_language finds calibration did not run; the back office shows the last one" >&2
        done
      else
        echo "   the finds map was not written or failed its check; finds keep the one they had" >&2
      fi

      # Restarted again at the end, now that the shelf has been rewritten under it. The
      # first restart put the new code in front of readers; this one is cheap and makes
      # sure nothing the rebuild wrote is being served by a process that started before
      # it existed.
      systemctl restart targum
    '
EOF

echo "== live now; rebuilding the shelf behind it =="
# Said plainly, because both halves surprise somebody the first time. The box is already
# serving the new code — that happened before this step — so a deploy interrupted from
# here on has still shipped. And the rebuild buys: --gloss reads the meanings that
# re-annotation left unbought, which on the first deploy after a languages change was
# "338 meanings bought" for a single text across 216 of them. That is live spend on
# somebody's card, and a deploy should not be the one command that does it quietly.
echo "   the box is serving the new code already; the rebuild below only rewrites pages"
echo "   it can buy word meanings (--gloss). Watch: ssh $HOST journalctl -u targum-deploy -f"
# The box is doing these on its own (the block above). Asked after, on a fresh connection
# each time, so there is nothing for an idle drop to take: a poll that cannot reach the
# box is a poll to repeat, not a deploy that failed — up to a point, because a box that
# has answered nothing for five minutes is a box to go and look at.
#
# A transient unit that ends well is unloaded, and systemctl calls a unit it no longer
# has "inactive", so inactive is the finish. One that ends badly stays loaded as
# "failed" until the next deploy clears it, above. is-active says either on stdout and
# exits 3 for both, which is not a failure of the asking; ssh's own trouble is 255.
asked() {
  local said rc=0
  said="$(ssh "${SSH_OPTS[@]}" "$HOST" "systemctl is-active targum-deploy.service" 2>/dev/null)" || rc=$?
  if [ "$rc" -eq 255 ]; then echo unreachable; else echo "${said:-unknown}"; fi
}
began=$SECONDS
polls=0
unanswered=0
while :; do
  state="$(asked)"
  case "$state" in
    inactive) break ;;
    failed)
      echo "   targum-deploy failed on the box:" >&2
      ssh "${SSH_OPTS[@]}" "$HOST" "journalctl -u targum-deploy -n 40 --no-pager" >&2
      exit 1 ;;
    active|activating|deactivating) unanswered=0 ;;
    unreachable)
      unanswered=$((unanswered + 1))
      if [ "$unanswered" -ge 20 ]; then
        echo "   the box has not answered for five minutes; the unit may still be running there" >&2
        echo "   (ssh $HOST journalctl -u targum-deploy -f)" >&2
        exit 1
      fi ;;
    *)
      echo "   targum-deploy is '$state', which this script does not understand" >&2
      exit 1 ;;
  esac
  polls=$((polls + 1))
  # A line every five minutes, so a two-hour rebuild does not read as a hung deploy.
  if [ $((polls % 20)) -eq 0 ]; then
    echo "   still running after $(( (SECONDS - began) / 60 ))m; journalctl -u targum-deploy on the box says how far"
  fi
  sleep 15
done
echo "   done"

echo "== verify =="
# The point of the whole exercise: a deploy that says it worked and did not is the
# thing this is meant to stop. Ask the box, over TLS, the way a reader would.
for attempt in $(seq 1 30); do
  if curl -fsS --max-time 5 "https://$DOMAIN/health" 2>/dev/null | grep -q '"ok": *true'; then
    echo "   https://$DOMAIN/health is ok"
    # With the service's environment, or it reports every secret as missing. Through
    # systemd, because targum.env is in systemd's format, not the shell's: a value with
    # a space or an angle bracket in it is fine there and a syntax error here.
    ssh "${SSH_OPTS[@]}" "$HOST" "systemd-run --quiet --wait --pipe --collect --uid=targum --gid=targum \
      --setenv=HOME=/srv/targum -p EnvironmentFile=/etc/targum/targum.env \
      /usr/local/bin/targum preflight \
      --store /var/lib/targum/targum.db --out /var/lib/targum/targums" || true
    # The topics lexicon against the box's own yardsticks (targum-internal#607). A miss
    # is a warning with the lemmas it lists, not a failed deploy: the code is live and
    # serving, and the cure is a tagging run on the laptop, not a rollback.
    if ! ssh "${SSH_OPTS[@]}" "$HOST" "systemd-run --quiet --wait --pipe --collect --uid=targum --gid=targum \
      --setenv=HOME=/srv/targum -p EnvironmentFile=/etc/targum/targum.env \
      /usr/local/bin/targum topics check"; then
      echo "   targum topics check: the lexicon misses lemmas the readers are measured on (above)" >&2
    fi
    echo
    echo "Deployed."
    exit 0
  fi
  sleep 2
done

echo "   health check never passed" >&2
ssh "${SSH_OPTS[@]}" "$HOST" "journalctl -u targum -n 40 --no-pager" >&2
exit 1
