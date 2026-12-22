#!/bin/sh
# Everything that can be tested without starting the game, in one command. The parts run at the same time.
#   tools/test_offline.sh            mod checker + unit tests + scenario dry-runs
#   tools/test_offline.sh --render   also render every anim next to vanilla into build/render/
set -e
cd "$(dirname "$0")/.."
PY="${PYTHON:-.venv/bin/python}"
[ -f vanilla/Portraits.xml ] || tools/fetch_vanilla.sh
OUT=$(mktemp -d "${TMPDIR:-/tmp}/celeste-test.XXXXXX")
trap 'rm -rf "$OUT"' EXIT
pids=
part() { name=$1; shift; "$PY" -I "$@" > "$OUT/$name" 2>&1 & pids="$pids $name:$!"; }
part check_mod tools/check_mod.py --quiet
for t in tests/test_*.py; do t=$(basename "$t"); part "$t" -m unittest discover -s tests -p "$t"; done
for s in tests/scenarios*.toml; do part "$(basename "$s")" tools/ingame_test.py --dry-run --scenarios "$s"; done
bad=0
for p in $pids; do
  st=ok; wait "${p#*:}" || { st=FAILED; bad=1; }
  echo "== ${p%%:*}: $st"; cat "$OUT/${p%%:*}"
done
[ $bad = 0 ] || exit 1
if [ "$1" = "--render" ]; then echo "== render"; $PY -I tools/render_anims.py --no-gif; fi
