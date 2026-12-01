"""The deploy brings every built copy's English into line before it writes any page
(targum-internal#774): after the catalogue is placed, before the rebuild, as the targum
user and never as root."""

from __future__ import annotations

from pathlib import Path

DEPLOY = (Path(__file__).resolve().parent.parent / "deploy" / "deploy.sh").read_text(
    encoding="utf-8"
)


def test_the_refresh_runs_after_the_catalogue_and_before_the_rebuild() -> None:
    placed = DEPLOY.index("install -o root -g targum -m 0640 /tmp/catalogue.json")
    refreshed = DEPLOY.index("/usr/local/bin/targum english --out /var/lib/targum/targums")
    rebuilt = DEPLOY.index("/usr/local/bin/targum rebuild --words")
    assert placed < refreshed < rebuilt


def test_the_refresh_runs_as_the_targum_user() -> None:
    at = DEPLOY.index("/usr/local/bin/targum english")
    unit = DEPLOY[DEPLOY.rindex("systemd-run", 0, at) : at]
    assert "--uid=targum" in unit and "--gid=targum" in unit
