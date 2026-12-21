#!/bin/sh
# Rebuild everything generated in mod/ and mod_names/ from vanilla + the generated sheets, in order.
#   usage: tools/rebuild_all.sh [<mod root> [<names mod root>]]      (default: mod mod_names)
# Needs: vanilla/ (tools/fetch_vanilla.sh) and the Nano Banana results under portrait_kit/
# (gitignored: portrait_kit/sheets, portrait_kit/sprites/results, portrait_kit/sprites/boss_results).
# Writes portrait_kit/sprites/built/ on the way (the redraw that the Badeline builds recolour).
set -e
cd "$(dirname "$0")/.."
M="${1:-mod}"
N="${2:-mod_names}"
PY="${PYTHON:-.venv/bin/python}"
R=portrait_kit/sprites
for need in vanilla/characters/player vanilla/Sprites.xml vanilla/Portraits.xml vanilla/dialog \
            portrait_kit/sheets $R/results $R/boss_results; do
  [ -e "$need" ] || { echo "missing $need (vanilla: tools/fetch_vanilla.sh; sheets: not in the repo)"; exit 1; }
done
run() { echo "== $*"; "$PY" -I "$@"; }

# DeepSeek-chan: vanilla recolour first (also every frame the redraw does not cover), Theo carried
# on her back, then the redraw on top
run tools/build_skin.py vanilla/characters vanilla/Sprites.xml "$M"
run tools/recolor_carry_theo.py vanilla/characters/player "$M"
run tools/build_player_sprites.py vanilla/characters vanilla/Sprites.xml $R/results "$M"
# Claude-chan (Theo, Chapter 5 crystal)
run tools/build_theo_sprites.py vanilla/characters docs/sprite_kit/anim "$M"
# Proxy-chan: Badeline, her Chapter 6 boss, Badeline-as-player, the replay ghost, main Sprites.xml
run tools/build_boss_sprites.py vanilla/characters docs/boss_kit/sheets/plan.json $R/boss_results "$M"
run tools/build_badeline_sprites.py vanilla/characters vanilla/Sprites.xml "$M" $R/built --badeline=px
run tools/build_player_modes.py vanilla/characters vanilla/Sprites.xml "$M" $R/built
# dialogue portraits and boxes
run tools/build_portraits.py portrait_kit/sheets vanilla "$M" --badeline=px
run tools/build_textboxes.py vanilla/portraits "$M" --badeline=px
# the optional names mod
run tools/build_names.py vanilla/dialog "$N"
echo "rebuilt $M and $N"
