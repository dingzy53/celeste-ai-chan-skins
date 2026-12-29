#!/bin/sh
# Copy the publishable part of this (private, working) repository into a fresh folder with a new git
# history, for the public GitHub repository. The history here holds images that must not go public
# (Celeste's own frames used as guide sheets, third-party references); a fresh repository has none.
#
#   tools/make_public_repo.sh DEST [ARCHIVE]
#     DEST     new folder (must not exist): the public repository, one commit on main
#     ARCHIVE  optional folder: copies of the tracked files left out, so nothing is only in git history
#   tools/make_public_repo.sh --sync CLONE
#     CLONE    the existing clone of the public repository (no uncommitted changes): its files are made
#              the same as a fresh copy, uncommitted, to be looked at with git diff
#
# Left out: archive/ (unused designs, old notes and screenshots), every image in the Nano Banana kits
# (docs/*_kit/: vanilla guide sheets and work-in-progress results; their prompts and plans stay), and the
# working notes (TODO.md, docs/PUBLISHING.md, RELEASE_REQUIREMENTS.md, IMAGE_INVENTORY.md).
# Only tracked files are copied, so ref/, vanilla/, portrait_kit/, build/ and dist/ never leave this folder.
set -e
cd "$(dirname "$0")/.."
SYNC=
if [ "$1" = "--sync" ]; then
  SYNC=$2
  [ -d "$SYNC/.git" ] || { echo "usage: $0 --sync CLONE (absolute path)"; exit 2; }
  [ -z "$(git -C "$SYNC" status --porcelain)" ] || { echo "$SYNC has uncommitted changes"; exit 2; }
  TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
  set -- "$TMP/copy"
fi
DEST=$1; ARCHIVE=$2
[ -n "$DEST" ] || { echo "usage: $0 DEST [ARCHIVE] | --sync CLONE"; exit 2; }
[ ! -e "$DEST" ] || { echo "$DEST exists"; exit 2; }

left_out() {   # reads paths on stdin, prints the ones that stay private
  grep -E '(^|/)nanobanana_state\.json$|^tools/nano_banana/(run\.lock$|jobs/|logs/|evidence/)|^archive/|^docs/.*_kit/.*\.(png|gif|jpg|jpeg|webp)$|^docs/[^/]+\.(png|gif)$|^TODO\.md$|^docs/(PUBLISHING|RELEASE_REQUIREMENTS|IMAGE_INVENTORY)\.md$'
}

LIST=$(mktemp); OUT=$(mktemp)
git ls-files > "$LIST"
left_out < "$LIST" > "$OUT" || true
mkdir -p "$DEST"
grep -v -x -F -f "$OUT" "$LIST" | while IFS= read -r f; do
  mkdir -p "$DEST/$(dirname "$f")"; cp -p "$f" "$DEST/$f"
done
if [ -n "$ARCHIVE" ]; then
  while IFS= read -r f; do
    mkdir -p "$ARCHIVE/$(dirname "$f")"; cp -p "$f" "$ARCHIVE/$f"
  done < "$OUT"
  echo "archive: $(wc -l < "$OUT" | tr -d ' ') files -> $ARCHIVE"
fi
rm -f "$LIST" "$OUT"

# links in the public markdown must still resolve
SRC=$(pwd)
cd "$DEST"
bad=0
for md in $(find . -name '*.md' -not -path './.git/*'); do
  d=$(dirname "$md")
  for l in $(grep -o -E '\]\([^)# ]+' "$md" | sed 's/^](//'); do
    case "$l" in *://*|mailto:*) continue;; esac
    [ -e "$d/$l" ] || { echo "broken link in $md: $l"; bad=1; }
  done
done
if [ -n "$SYNC" ]; then
  rsync -rlpc --delete --exclude .git --exclude .DS_Store "$DEST/" "$SYNC/"
  echo "synced $SYNC: $(git -C "$SYNC" status --porcelain | wc -l | tr -d ' ') changes to commit"
  exit $bad
fi
git init -q -b main
# the public history uses GitHub's no-reply address, not the private e-mail of the commits here
git config user.name "${PUBLIC_NAME:-$(git -C "$SRC" config user.name)}"
git config user.email "${PUBLIC_EMAIL:-47380935+dingzy53@users.noreply.github.com}"
git add -A
VER=$(sed -n 's/^  Version: //p' mod/everest.yaml | head -1)
git -c commit.gpgsign=false commit -q -m "DeepSeek-chan maid skin for Celeste (v$VER)"
echo "public repo: $(git ls-files | wc -l | tr -d ' ') files, $(du -sh . | cut -f1) -> $DEST"
exit $bad
