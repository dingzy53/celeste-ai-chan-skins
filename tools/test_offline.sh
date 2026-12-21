#!/bin/sh
# Everything that can be tested without starting the game, in one command (seconds, not minutes).
#   tools/test_offline.sh            mod checker + unit tests + scenario dry-run
#   tools/test_offline.sh --render   also render every anim next to vanilla into build/render/
set -e
cd "$(dirname "$0")/.."
PY="${PYTHON:-.venv/bin/python}"
[ -f vanilla/Portraits.xml ] || tools/fetch_vanilla.sh
echo "== check_mod";  $PY -I tools/check_mod.py --quiet
echo "== unit tests"; $PY -I -m unittest discover -s tests
echo "== scenarios";  $PY -I tools/ingame_test.py --dry-run
if [ "$1" = "--render" ]; then echo "== render"; $PY -I tools/render_anims.py --no-gif; fi
