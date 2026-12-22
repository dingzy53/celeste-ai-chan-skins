#!/bin/sh
# The whole test before a release, in one command: offline checks, then every in-game scenario on the release zips
# (about 30 minutes; the game window must stay in front: hands off keyboard and mouse). Fails when
# - an offline check fails, or something the mods ship has no scenario (coverage);
# - a checkpoint picture or selfie on the screen is not ours, or a scene does not come up.
# Then look at build/test/<run>/summary.png: sprites and portraits still need an eye.
# Your saves are not used: the game runs with a save folder of the run's own.
set -e
cd "$(dirname "$0")/.."
tools/build_release.sh
tools/test_offline.sh
"${PYTHON:-.venv/bin/python}" -I tools/ingame_test.py --full --install zip
