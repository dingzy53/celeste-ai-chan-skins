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

fail() { echo "$1" >&2; exit 1; }
names() { sed -n 's/^- Name: //p' "$1/everest.yaml" | tr -d '\r'; }

# Check every destination before the first rsync --delete or rm.
for f in "$BL" "$STATE"; do
  if [ -L "$f" ] || { [ -e "$f" ] && [ ! -f "$f" ]; }; then
    fail "expected an ordinary file: $f"
  fi
done
for d in mod mod_names mod_story; do
  [ -f "$d/everest.yaml" ] || fail "missing $d/everest.yaml"
  N=$(names "$d")
  case "$N" in ''|*[!A-Za-z0-9_]*) fail "invalid Name in $d/everest.yaml";; esac
  dir="$MODS/${N}_dev"
  [ ! -L "$dir" ] || fail "refusing to follow a linked dev folder: $dir"
  if [ -e "$dir" ]; then
    [ -f "$dir/everest.yaml" ] && [ ! -L "$dir/everest.yaml" ] && [ ! -e "$dir/.git" ] &&
      [ "$(names "$dir")" = "$N" ] || fail "unexpected dev folder: $dir"
  fi
done
# installed zips of mod $1, whatever they are called (Olympus: <Name>.zip, by hand: <Name>-<version>.zip)
zips_of() {
  for z in "$MODS"/*.zip; do
    [ -e "$z" ] || continue
    unzip -p "$z" everest.yaml 2>/dev/null | tr -d '\r' | awk -v name="$1" '
      /^-([ \t]|$)/ { count++ }
      /^- +Name: */ { if ($3 == name) ours = 1 }
      END { exit !(count == 1 && ours) }' && basename "$z"
  done
  return 0
}

if [ "$1" = "off" ]; then
  for d in mod mod_names mod_story; do
    rm -rf "$MODS/$(names "$d")_dev"
  done
  if [ -f "$BL" ]; then
    tmp=$(mktemp "$BL.XXXXXX")
    trap 'rm -f "$tmp"' EXIT
    awk -v m="$MARK" -v st="$STATE" '
      BEGIN { while ((getline l < st) > 0) { sub(/\r$/, "", l); added[l] = 1 } }
      { key = $0; sub(/\r$/, "", key) }
      key == m { skip = 1; next }
      skip { skip = 0; next }
      (key in added) { next }
      { print }' "$BL" > "$tmp"
    mv "$tmp" "$BL"
  fi
  rm -f "$STATE"
  echo "dev folders removed; zips enabled again"
  exit 0
fi

for d in mod mod_names mod_story; do
  N=$(names "$d")
  rsync -a --delete --exclude .DS_Store "$d/" "$MODS/${N}_dev/"
  zips_of "$N" | while IFS= read -r b; do
    if [ ! -f "$BL" ] || ! tr -d '\r' < "$BL" | grep -qxF -e "$b"; then
      [ -s "$BL" ] && [ "$(tail -c1 "$BL")" != "" ] && echo >> "$BL"   # no final newline: add one
      printf '%s\n' "$b" >> "$BL"
      printf '%s\n' "$b" >> "$STATE"
    fi
  done
  echo "synced $d/ -> Mods/${N}_dev/"
done
