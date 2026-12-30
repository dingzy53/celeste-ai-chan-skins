#!/bin/sh
# Copy the vanilla files the build and test tools compare against into vanilla/ (gitignored).
# Reads the installed game only; it never starts it.
#   usage: tools/fetch_vanilla.sh [<Celeste Resources dir>]
set -e
cd "$(dirname "$0")/.."
C="${1:-${CELESTE:-$HOME/Library/Application Support/Steam/steamapps/common/Celeste/Celeste.app/Contents/Resources}}"
[ -d "$C/Content" ] || { echo "Celeste not found at: $C (pass the Resources dir or set CELESTE)"; exit 1; }
PY="${PYTHON:-.venv/bin/python}"
mkdir -p vanilla/portraits vanilla/dialog
cp "$C/Content/Graphics/Sprites.xml" "$C/Content/Graphics/Portraits.xml" "$C/Content/Graphics/CompleteScreens.xml" vanilla/
cp "$C/Content/Dialog/"*.txt vanilla/dialog/
"$PY" -I tools/unpack_atlas.py "$C/Content/Graphics/Atlases" Gameplay vanilla characters/ collectables/ objects/refill objects/refillTwo
"$PY" -I tools/unpack_atlas.py "$C/Content/Graphics/Atlases" Gameplay vanilla/gameplay cutscenes/payphone
"$PY" -I tools/unpack_atlas.py "$C/Content/Graphics/Atlases" Portraits vanilla/portraits
# Story art (chapter-end screens, Farewell, checkpoint pictures), padded to the frame the game places them in.
for a in ForsakenCity OldSite CelestialResort Cliffside MirrorTemple TheFall SummitIntro SummitEnd Core Farewell Checkpoints; do
  "$PY" -I tools/unpack_atlas.py --pad "$C/Content/Graphics/Atlases" $a vanilla/story/$a
done
"$PY" -I tools/unpack_atlas.py --pad "$C/Content/Graphics/Atlases" Portraits vanilla/story/selfie selfie
echo "vanilla/ is up to date"
