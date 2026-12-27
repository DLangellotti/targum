#!/usr/bin/env bash
# Run once, as root, on a fresh Debian or Ubuntu box. Idempotent: running it twice
# changes nothing the second time.
#
#   scp -r deploy root@box:/tmp/ && ssh root@box bash /tmp/deploy/provision.sh
set -euo pipefail

DOMAIN="${DOMAIN:-targum.page}"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "== packages =="
apt-get update -qq
apt-get install -y -qq curl ca-certificates debian-keyring debian-archive-keyring apt-transport-https sqlite3 ffmpeg
# What WeasyPrint sets the week's sheet through (targum-internal#415): Pango, its
# FreeType half, HarfBuzz's subsetter for the embedded faces, one font for anything the
# embedded faces do not draw, and URW's P052, which fontconfig gives for Palatino — the
# Latin reading face and the wordmark's (design.md §3), which the box has no copy of.
# The `print` extra in the tool is the Python half.
apt-get install -y -qq --no-install-recommends libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz-subset0 fonts-dejavu-core fonts-urw-base35

echo "== caddy =="
if ! command -v caddy >/dev/null; then
  curl -fsSL https://dl.cloudsmith.io/public/caddy/stable/gpg.key \
    | gpg --dearmor -o /usr/share/keyrings/caddy-stable-archive-keyring.gpg
  curl -fsSL https://dl.cloudsmith.io/public/caddy/stable/debian.deb.txt \
    > /etc/apt/sources.list.d/caddy-stable.list
  apt-get update -qq && apt-get install -y -qq caddy
fi

echo "== user and directories =="
# A service account with no shell and no home to log into. targum parses documents from
# the open internet; it should own as little of this box as possible.
id -u targum >/dev/null 2>&1 || useradd --system --shell /usr/sbin/nologin --home-dir /srv/targum targum
install -d -o targum -g targum -m 0755 /srv/targum
# Everything that cannot be rebuilt lives here, and it is the only path the unit may
# write to. Backups land in it too, then leave the box on a separate schedule.
install -d -o targum -g targum -m 0750 /var/lib/targum /var/lib/targum/targums \
  /var/lib/targum/models /var/lib/targum/cache /var/lib/targum/backups
install -d -o root -g root -m 0750 /etc/targum
install -d -o caddy -g caddy -m 0755 /var/log/caddy

echo "== uv, for the targum user =="
if [ ! -x /usr/local/bin/uv ]; then
  curl -fsSL https://astral.sh/uv/install.sh | env UV_INSTALL_DIR=/usr/local/bin sh
fi

echo "== yt-dlp, and the token minter that makes it work here =="
# Two halves of one thing, so they are provisioned together and pinned together.
#
# yt-dlp is a subprocess rather than a dependency (see video/youtube.py), and the box
# needs it as much as a laptop does: Library.prepare opens a YouTube paste to a hosted
# fetch, so without it every one of those fails at the button. The distribution's package
# is old enough to be broken by YouTube on arrival; uv is already here, so it installs
# the binary and the plugin into one environment where yt-dlp finds the plugin itself and
# nothing has to pass --plugin-dirs.
#
# As `targum`, not as root, because that is where the tool already lives — the box's
# /usr/local/bin/yt-dlp is a symlink into /srv/targum/.local, put there beside the targum
# tool itself. Installed as root it would be a second copy in root's uv directory,
# shadowed by the symlink, and the plugin would go to the copy nobody runs. That is the
# shape of "preflight says the minter is fine and imports still fail".
# A JavaScript runtime, which YouTube extraction now requires and which is a separate
# thing from the token minter below — the box needed both, and having only one of them
# fails exactly like having neither. yt-dlp says `JS runtimes: none` and then reports the
# bot check, so the runtime is easy to mistake for the minter not working.
#
# deno rather than the node installed below, because deno is the one yt-dlp enables by
# default: with it on the PATH nothing has to pass --js-runtimes, and targum's argv stays
# a description of what it wants rather than of how this box is furnished.
if ! command -v deno >/dev/null; then
  apt-get install -y -qq unzip
  curl -fsSL https://deno.land/install.sh | DENO_INSTALL=/usr/local sh -s -- -y --no-modify-path
fi
# Somewhere to write. The unit runs with ProtectHome=true and /var/lib/targum as its only
# writable tree, so a runtime that caches under $HOME would fail there and nowhere else —
# in a build, on a reader's import, rather than here.
install -d -o targum -g targum -m 0750 /var/lib/targum/cache/deno

# The minter and its yt-dlp plugin, pinned together: 2.0.0 closed GHSA-qpv9-8xfj-xx9m, a
# request from the network or a page in a browser running code through the minter's
# server, and 2.0.0 is also the first release that takes --host (targum-internal#781).
BGUTIL_VERSION="${BGUTIL_VERSION:-2.0.2}"
YTDLP_PY=/srv/targum/.local/share/uv/tools/yt-dlp/bin/python
# Asked as targum, like everything else that runs inside the tool. The environment's
# python run as root writes root-owned __pycache__ into it (its _virtualenv.pth imports a
# module at every start), and the nightly upgrade, as targum, then cannot take the old
# environment apart: it stopped on exactly that for 18 hours on 2026-10-22, with
# bin/yt-dlp already gone (targum-internal#513).
# It asks for the pinned version, not just a plugin: with a check for any plugin, a bumped
# BGUTIL_VERSION rebuilt the server below and left the plugin a protocol behind until the
# nightly upgrade moved it (targum-internal#781).
has_plugin() {
  [ -x "$YTDLP_PY" ] && runuser -u targum -- "$YTDLP_PY" -c \
    'import importlib.metadata as m,sys; sys.exit(0 if m.version("bgutil-ytdlp-pot-provider") == sys.argv[1] else 1)' \
    "$BGUTIL_VERSION" 2>/dev/null
}
# The plugin is pinned to the version of the minter installed below: the two speak
# one protocol, and the daily upgrade at the end of this script moves yt-dlp alone.
# `yt-dlp-ejs` is the challenge solver deno runs: a pip install of yt-dlp does not carry
# it, and without it every YouTube run warned "n challenge solving failed: Some formats
# may be missing" on the box (2026-11-03). Unpinned, and upgraded nightly with yt-dlp,
# because it tracks YouTube's player as yt-dlp does.
if ! has_plugin; then
  # --force because the tool is usually already installed without the plugin, and `uv
  # tool install` is otherwise a no-op that would leave it that way.
  runuser -u targum -- env HOME=/srv/targum UV_TOOL_BIN_DIR=/srv/targum/.local/bin \
    /usr/local/bin/uv tool install --quiet --force yt-dlp \
    --with "bgutil-ytdlp-pot-provider==$BGUTIL_VERSION" --with yt-dlp-ejs
  ln -sfn /srv/targum/.local/bin/yt-dlp /usr/local/bin/yt-dlp
  has_plugin || { echo "   the yt-dlp plugin did not install" >&2; exit 1; }
fi

# The other half. YouTube asks an unfamiliar address to prove it is a browser and a
# datacenter IP is the definition of unfamiliar; measured 2026-09-04, the same video
# answered on a laptop and came back "Sign in to confirm you're not a bot" here. The
# documented alternative is a cookie file, which is a Google session living on the box
# with a ban as its failure mode. This mints a token instead: no account, nothing to ban.
#
# Pinned. The provider tracks YouTube's changes, so a floating clone is a box whose
# YouTube door breaks on somebody else's merge; bumping this is a decision with a
# deploy behind it. BGUTIL_VERSION is set above, beside the plugin it also pins.
id -u bgutil >/dev/null 2>&1 || useradd --system --shell /usr/sbin/nologin --home-dir /srv/bgutil bgutil
install -d -o bgutil -g bgutil -m 0755 /srv/bgutil
if ! command -v node >/dev/null || [ "$(node --version | cut -c2- | cut -d. -f1)" -lt 22 ]; then
  # The distribution's own, wherever it is new enough — Ubuntu 26.04 offers Node 22, and
  # a third apt source on a box that has two is a cost with nothing bought. NodeSource
  # only where the archive is genuinely too old, which is Debian 12 and its Node 18.
  apt-get install -y -qq nodejs npm
  if ! command -v node >/dev/null || [ "$(node --version | cut -c2- | cut -d. -f1)" -lt 22 ]; then
    curl -fsSL https://deb.nodesource.com/setup_22.x | bash -
    apt-get install -y -qq nodejs
  fi
fi
if [ ! -f /srv/bgutil/server/build/main.js ] \
  || [ "$(cat /srv/bgutil/.version 2>/dev/null || true)" != "$BGUTIL_VERSION" ]; then
  apt-get install -y -qq git
  rm -rf /srv/bgutil/src
  git clone --quiet --single-branch --branch "$BGUTIL_VERSION" \
    https://github.com/Brainicism/bgutil-ytdlp-pot-provider.git /srv/bgutil/src
  rm -rf /srv/bgutil/server
  mv /srv/bgutil/src/server /srv/bgutil/server
  rm -rf /srv/bgutil/src
  (cd /srv/bgutil/server && npm ci --silent && npx --yes tsc)
  echo "$BGUTIL_VERSION" > /srv/bgutil/.version
  chown -R bgutil:bgutil /srv/bgutil
  restart_minter=1
fi
# The minter listens on every interface and cannot be told not to — see the file this
# installs. So the port is closed to everything but this machine before the service that
# opens it is ever started, and in that order.
install -o root -g root -m 0644 "$HERE/nftables-targum.conf" /etc/nftables-targum.conf
grep -q 'nftables-targum.conf' /etc/nftables.conf \
  || printf '\ninclude "/etc/nftables-targum.conf"\n' >> /etc/nftables.conf
systemctl enable --now nftables
systemctl reload nftables 2>/dev/null || systemctl restart nftables
nft list table inet targum >/dev/null || { echo "   the 4416 guard is not loaded" >&2; exit 1; }

cmp -s "$HERE/bgutil-pot.service" /etc/systemd/system/bgutil-pot.service || restart_minter=1
install -o root -g root -m 0644 "$HERE/bgutil-pot.service" /etc/systemd/system/bgutil-pot.service
systemctl daemon-reload
systemctl enable --now bgutil-pot
# `enable --now` starts a stopped minter and leaves a running one alone: on 2026-12-27
# the 2.0.2 build and the --host unit went in under a 1.3.2 process three days old, and
# its ping still said 1.3.2 (targum-internal#781). A new build or a new unit restarts it.
if [ -n "${restart_minter:-}" ]; then
  systemctl restart bgutil-pot
fi
# Proof rather than a hope. `targum preflight` knocks on the same door at deploy, but a
# provision that leaves this dead is one whose next symptom is a reader's failed import.
for _ in 1 2 3 4 5 6 7 8 9 10; do
  curl -fsS --max-time 2 http://127.0.0.1:4416/ping >/dev/null && break || sleep 2
done
curl -fsS --max-time 2 http://127.0.0.1:4416/ping \
  || echo "   WARNING: the minter is not answering — journalctl -u bgutil-pot"

echo "== configuration =="
if [ ! -f /etc/targum/targum.env ]; then
  install -o root -g root -m 0600 "$HERE/targum.env.example" /etc/targum/targum.env
  echo "   wrote /etc/targum/targum.env — FILL IT IN before starting"
fi
install -o root -g root -m 0644 "$HERE/targum.service" /etc/systemd/system/targum.service
sed "s/targum\.page/$DOMAIN/g" "$HERE/Caddyfile" > /etc/caddy/Caddyfile
systemctl daemon-reload
caddy validate --config /etc/caddy/Caddyfile >/dev/null
# validate ran as root and may have created the log file root-owned; the service runs as caddy.
chown -R caddy:caddy /var/log/caddy
systemctl reload caddy || systemctl restart caddy

echo "== nightly backup and health watch =="
# Two timers, carried by every deploy after this one as well (targum-internal#16, #20).
# The backup was a line in /etc/cron.d until 2026-09-27, written here once and carried by
# nothing after; its history — the empty database it copied for a month, the failures
# cron threw away — is in the comments of deploy/targum-backup.service, which is the
# same command with the same flags.
#
# Both do nothing new until targum.env is filled in. The backup keeps fourteen copies
# beside the database; with TARGUM_BACKUP_TO and TARGUM_BACKUP_AGE_RECIPIENT it seals
# them with age and sends them off the box. The watch knocks on /health and mails
# TARGUM_ALERT_TO when it stops answering. `journalctl -u targum-backup`,
# `journalctl -u targum-health`.
apt-get install -y -q --no-install-recommends age rclone
for unit in targum-backup.service targum-backup.timer targum-health.service targum-health.timer; do
  install -o root -g root -m 0644 "$HERE/$unit" "/etc/systemd/system/$unit"
done
systemctl daemon-reload
systemctl enable --now targum-backup.timer targum-health.timer
rm -f /etc/cron.d/targum-backup

# yt-dlp, kept current. Instagram and YouTube change their pages without notice and
# yt-dlp follows within days; a box that only ever installed it once is a box whose video
# doors break on a date nobody chose and stay broken until somebody deploys
# (targum-internal#255). So once a day, at a quiet hour, it is moved to the newest
# release and nothing else is: `--upgrade` with the plugin pinned upgrades yt-dlp alone,
# and a day with no new release is a no-op. As targum, for the reason the install above
# gives; through systemd-run for the backup's reason — `journalctl -u targum-ytdlp`.
# Not inside targum.service, whose ProtectHome would refuse the write to /srv/targum.
# A failed night mails TARGUM_ALERT_TO through `targum ytdlp-stopped`: MAILTO=root reaches
# nobody on a box with no mail transfer agent, and an install that stops halfway has
# already deleted bin/yt-dlp (2026-10-22, targum-internal#513).
cat > /etc/cron.d/targum-ytdlp <<CRON
MAILTO=root
30 3 * * * root systemd-run --quiet --wait --collect --unit=targum-ytdlp --uid=targum --gid=targum --setenv=HOME=/srv/targum --setenv=UV_TOOL_BIN_DIR=/srv/targum/.local/bin /usr/local/bin/uv tool install --quiet --upgrade yt-dlp --with bgutil-ytdlp-pot-provider==$BGUTIL_VERSION --with yt-dlp-ejs || systemd-run --quiet --wait --collect --uid=targum --gid=targum --setenv=HOME=/srv/targum -p EnvironmentFile=/etc/targum/targum.env /usr/local/bin/targum ytdlp-stopped
CRON
chmod 0644 /etc/cron.d/targum-ytdlp

cat <<EOF

Provisioned. Four things left, none of them this script's to do:

  1. Fill in /etc/targum/targum.env    (chmod 600, secrets only here)
  2. Point $DOMAIN's A record at this box, and wait for it
  3. From your laptop:  TARGUM_HOST=root@$DOMAIN ./deploy/deploy.sh
  4. Harden it — swap, security updates, keys-only SSH, a firewall — with a second
     terminal at hand:  bash $HERE/harden.sh --dry-run, then without --dry-run

And to get the backups off this disk, which is the one failure the nightly copy
does not cover, and to be told when /health stops answering: the switch-on steps
in deploy/README.md, under "Backups off the box" and "Alerts".
EOF
