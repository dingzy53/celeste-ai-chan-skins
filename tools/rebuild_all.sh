#!/bin/sh
# Rebuild everything generated in mod/ and mod_names/ from vanilla + the generated sheets.
#   usage: tools/rebuild_all.sh [<mod root> [<names mod root>]]      (default: mod mod_names)
# Independent groups run at the same time (about 5 minutes); each group's output is in build/rebuild/<group>.log.
# To try a builder change, rebuild into a copy and compare: cp -R mod /tmp/m; tools/rebuild_all.sh /tmp/m /tmp/n; diff -rq mod /tmp/m
# Needs: vanilla/ (tools/fetch_vanilla.sh) and the Nano Banana results under portrait_kit/, ref/mom/ and
# tools/nano_banana/jobs/ (all gitignored). Writes portrait_kit/sprites/built/ on the way (the redraw
# that the Badeline builds recolour). mod_story/ has its own builders: build_story_art.py, build_checkpoints.py.
set -e
cd "$(dirname "$0")/.."
M="${1:-mod}"
N="${2:-mod_names}"
PY="${PYTHON:-.venv/bin/python}"
V=vanilla/characters
R=portrait_kit/sprites
C=portrait_kit/cast
J=tools/nano_banana/jobs/nano-banana
PHONE=vanilla/gameplay/cutscenes/payphone
LOG=build/rebuild
for need in $V/player vanilla/Sprites.xml vanilla/Portraits.xml vanilla/dialog $PHONE \
            portrait_kit/sheets $R/results $R/boss_results $R/theo_dress $C/sheets $C/sprites \
            portrait_kit/rice/sheets ref/mom/silhouette_shh.png $J-npc-rest/results $J-refill/results; do
  [ -e "$need" ] || { echo "missing $need (vanilla: tools/fetch_vanilla.sh; sheets: not in the repo)"; exit 1; }
done
mkdir -p $LOG
run() { echo "== $*"; "$PY" -I "$@"; }

# DeepSeek-chan: vanilla recolour first (also every frame the redraw does not cover), Theo carried on
# her back, then the redraw on top. Proxy-chan (Badeline, her boss, Badeline-as-player) and the replay
# ghost are made from it; the payphone comes last, because it adds its block to the same Sprites.xml.
player() {
  run tools/build_skin.py $V vanilla/Sprites.xml "$M"
  run tools/recolor_carry_theo.py $V/player "$M"
  run tools/build_player_sprites.py $V vanilla/Sprites.xml $R/results "$M"
  run tools/build_boss_sprites.py $V docs/boss_kit/sheets/plan.json $R/boss_results "$M"
  run tools/build_badeline_sprites.py $V vanilla/Sprites.xml "$M" $R/built --badeline=px
  run tools/build_player_modes.py $V vanilla/Sprites.xml "$M" $R/built
  run tools/build_payphone.py $PHONE "$M" $C/sprites/payphone $J-payphone-lock/results $J-payphone-rest/results
  run tools/build_payphone_monster.py $PHONE "$M" $C/sprites/payphone_monster \
    $J-payphone-monster-lock/results $J-payphone-monster-rest/results
}
# Claude-chan in her white dress (Theo, Chapter 5 crystal); without THEO_DESIGN it is the old brown one
theo() { THEO_DESIGN=dress run tools/build_theo_sprites.py $V $R/theo_dress "$M"; }
# GPT-chan and Gemini-chan in game
npc() { run tools/build_npc_sprites.py vanilla "$M" $C/sprites/approved $J-npc-lock/results $J-npc-rest/results --require-all; }
portraits() {
  run tools/build_portraits.py portrait_kit/sheets vanilla "$M" --badeline=px
  run tools/build_textboxes.py vanilla/portraits "$M" --badeline=px
}
# the 1.6 cast's portraits, rice bowls, iron basins, and the names mod
small() {
  run tools/build_cast_portraits.py $C/sheets vanilla "$M"
  run tools/build_mom_silhouette.py ref/mom/silhouette_shh.png "$M"
  run tools/build_collectibles.py vanilla portrait_kit/rice/sheets "$M"
  run tools/build_refill.py $J-refill/results "$M"
  run tools/build_names.py vanilla/dialog "$N"
}

pids=
for g in player theo npc portraits small; do
  (set -e; $g) > "$LOG/$g.log" 2>&1 &
  pids="$pids $g:$!"
done
bad=0
for p in $pids; do
  if wait "${p#*:}"; then echo "${p%%:*}: done"; else echo "${p%%:*}: FAILED, see $LOG/${p%%:*}.log"; bad=1; fi
done
[ $bad = 0 ] && echo "rebuilt $M and $N"
exit $bad
