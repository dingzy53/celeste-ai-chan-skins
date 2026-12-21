#!/bin/sh
# Zip each mod folder into an Everest-installable archive (everest.yaml at zip root).
#   mod/        -> dist/DeepSeekChanMaidSkin-<ver>.zip  (skins, Claude-chan sprite, portraits)
#   mod_names/  -> dist/ClaudeChanNames-<ver>.zip       (optional: Theo is called Claude)
#   mod_story/  -> dist/DeepSeekChanStoryArt-<ver>.zip  (optional: selfies, chapter-end and Farewell art; global)
# Hidden files (.DS_Store, ._*) are left out: Everest wants only what the mod needs (docs/RELEASE_REQUIREMENTS.md).
set -e
cd "$(dirname "$0")/.."
mkdir -p dist
for d in mod mod_names mod_story; do
  [ -f "$d/everest.yaml" ] || continue
  NAME=$(sed -n 's/^- Name: //p' "$d/everest.yaml" | head -1)
  VER=$(sed -n 's/^  Version: //p' "$d/everest.yaml" | head -1)
  OUT="dist/$NAME-$VER.zip"
  rm -f "$OUT"
  (cd "$d" && zip -qr -X "../$OUT" . -x '.*' -x '*/.*')
  echo "$OUT"
done
