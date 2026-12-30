#!/bin/sh
# Zip each mod folder into an Everest-installable archive (everest.yaml at zip root).
#   mod/        -> dist/DeepSeekChanMaidSkin-<ver>.zip  (skins, Claude-chan sprite, portraits)
#   mod_names/  -> dist/ClaudeChanNames-<ver>.zip       (optional: Theo is called Claude)
#   mod_story/  -> dist/DeepSeekChanStoryArt-<ver>.zip  (optional: selfies, chapter-end and Farewell art; global)
# Hidden files (.DS_Store, ._*) are left out: Everest wants only what the mod needs.
set -e
cd "$(dirname "$0")/.."
fail() { echo "$1" >&2; exit 1; }
[ ! -L dist ] || fail "dist must not be a symlink"
mkdir -p dist
stage=$(mktemp -d dist/.release.XXXXXX)
trap 'rm -rf "$stage"' EXIT
set --
for d in mod mod_names mod_story; do
  [ -f "$d/everest.yaml" ] || fail "missing $d/everest.yaml"
  links=$(find "$d" ! -type d ! -type f -print)
  [ -z "$links" ] || fail "$d contains a symlink or special file"
  NAME=$(sed -n 's/^- Name: //p' "$d/everest.yaml" | tr -d '\r')
  VER=$(sed -n 's/^  Version: //p' "$d/everest.yaml" | tr -d '\r')
  case "$NAME" in ''|*[!A-Za-z0-9_]*) fail "invalid Name in $d/everest.yaml";; esac
  case "$VER" in ''|*[!0-9.]*) fail "invalid Version in $d/everest.yaml";; esac
  printf '%s\n' "$VER" | grep -Eq '^[0-9]+\.[0-9]+\.[0-9]+$' || fail "invalid Version in $d/everest.yaml"
  [ ! -e "$stage/$NAME" ] || fail "duplicate mod name: $NAME"
  touch "$stage/$NAME"
  OUT="$NAME-$VER.zip"
  [ ! -d "dist/$OUT" ] || fail "dist/$OUT is a directory"
  (cd "$d" && zip -qr -X -MM "../$stage/$OUT" . -x '.*' -x '*/.*')
  set -- "$@" "$OUT"
done
# Wait until all three archives built successfully before replacing the last good set.
for OUT do
  mv -f "$stage/$OUT" "dist/$OUT"
  echo "dist/$OUT"
done
