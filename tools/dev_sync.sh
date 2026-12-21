#!/bin/sh
# Develop against a loose mod folder instead of a zip: Everest watches loose folders and reloads
# changed textures while the game runs, so most sprite/portrait edits need no rebuild or restart.
#
#   tools/dev_sync.sh        copy mod/, mod_names/ and mod_story/ into Mods/<Name>_dev/ (run again after each build)
#                            and add the installed zips of the same mods to Mods/blacklist.txt
#   tools/dev_sync.sh off    remove the _dev folders and take the zips off the blacklist again
#
# Copies (rsync) rather than symlinks, so Everest's file watcher sees real file changes.
# Changes to Sprites.xml / Portraits.xml / SkinModHelperConfig.yaml still need a game restart.
set -e
cd "$(dirname "$0")/.."
C="${CELESTE:-$HOME/Library/Application Support/Steam/steamapps/common/Celeste/Celeste.app/Contents/Resources}"
MODS="$C/Mods"
BL="$MODS/blacklist.txt"
MARK="# added by celeste-deepseek-chan-skin tools/dev_sync.sh"   # older versions marked their lines
STATE="$MODS/.celeste-deepseek-chan-skin-dev"   # the blacklist lines this script added (Olympus rewrites the blacklist)
[ -d "$MODS" ] || { echo "no Mods folder at $MODS"; exit 1; }

names() { sed -n 's/^- Name: //p' "$1/everest.yaml" | head -1; }
# installed zips of mod $1, whatever they are called (Olympus: <Name>.zip, by hand: <Name>-<version>.zip)
zips_of() {
  for z in "$MODS"/*.zip; do
    [ -e "$z" ] || continue
    unzip -p "$z" everest.yaml 2>/dev/null | sed -n 's/^- Name: *//p' | head -1 | tr -d '\r' | grep -qxF "$1" \
      && basename "$z"
  done
  return 0
}

if [ "$1" = "off" ]; then
  for d in mod mod_names mod_story; do
    [ -f "$d/everest.yaml" ] && rm -rf "$MODS/$(names $d)_dev"
  done
  if [ -f "$BL" ]; then
    awk -v m="$MARK" -v st="$STATE" '
      BEGIN { while ((getline l < st) > 0) added[l] = 1 }
      $0 == m { skip = 1; next }
      skip { skip = 0; next }
      ($0 in added) { next }
      { print }' "$BL" > "$BL.tmp" && mv "$BL.tmp" "$BL"
  fi
  rm -f "$STATE"
  echo "dev folders removed; zips enabled again"
  exit 0
fi

for d in mod mod_names mod_story; do
  [ -f "$d/everest.yaml" ] || continue
  N=$(names $d)
  rsync -a --delete --exclude .DS_Store "$d/" "$MODS/${N}_dev/"
  zips_of "$N" | while IFS= read -r b; do
    if ! grep -qxF "$b" "$BL" 2>/dev/null; then
      [ -s "$BL" ] && [ "$(tail -c1 "$BL")" != "" ] && echo >> "$BL"   # no final newline: add one
      echo "$b" >> "$BL"
      echo "$b" >> "$STATE"
    fi
  done
  echo "synced $d/ -> Mods/${N}_dev/"
done
