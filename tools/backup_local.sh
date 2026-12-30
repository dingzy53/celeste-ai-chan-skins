#!/bin/sh
# Full backup to the local git server (remote `local`, never GitHub):
#   1. every branch and tag, as usual;
#   2. branch `backup`: one commit holding EVERY file of the working folder,
#      gitignored ones included (portrait_kit/ Nano Banana results, build/, vanilla/,
#      .venv/, dist/, ...). Nested repos (src/*) keep their .git renamed to `dot-git`.
# The snapshot's objects go to a temporary object store, so this repo's .git does not grow.
# Usage: tools/backup_local.sh [remote]   (default: local)
# Choose a trusted private remote. Git can expand URL rewrites, but cannot tell
# whether your SSH alias or a proxy forwards to a public service.
set -e
cd "$(dirname "$0")/.."
REPO=$(pwd)
REMOTE=${1:-local}
case "$REMOTE" in -*) echo "expected a remote name" >&2; exit 2;; esac
URL=$(git remote get-url --push --all "$REMOTE")
case "$URL" in
  ''|-*|*'
'*) echo "backup needs a single private push URL" >&2; exit 2;;
esac
if printf '%s\n' "$URL" | grep -Eiq '(^|[./@:])github\.com\.?([:/]|$)'; then
  echo "refusing to send a private backup to GitHub" >&2
  exit 2
fi

git push "$REMOTE" --all
git push "$REMOTE" --tags

STAGE=$(mktemp -d "${TMPDIR:-/tmp}/celeste-backup.XXXXXX")
trap 'rm -rf "$STAGE"' EXIT
mkdir "$STAGE/tree" "$STAGE/objects"

# Copy the folder (APFS clones: instant, no extra disk), without this repo's .git
find . -mindepth 1 -maxdepth 1 ! -name .git -exec sh -ec '
  dest=$1; shift
  for f do
    cp -cR "$f" "$dest/" 2>/dev/null || cp -R "$f" "$dest/"
  done' _ "$STAGE/tree" {} +
# git will not store a directory named .git: keep nested ones as `dot-git`
find "$STAGE/tree" -depth -name .git -exec sh -ec '
  for g do
    dest="${g%/*}/dot-git"
    if [ -e "$dest" ] || [ -L "$dest" ]; then echo "dot-git already exists" >&2; exit 1; fi
    mv "$g" "$dest"
  done' _ {} +

export GIT_DIR="$REPO/.git" GIT_INDEX_FILE="$STAGE/index"
export GIT_OBJECT_DIRECTORY="$STAGE/objects" GIT_ALTERNATE_OBJECT_DIRECTORIES="$REPO/.git/objects"
(cd "$STAGE/tree" && GIT_WORK_TREE=. git add -A -f .)
TREE=$(git write-tree)
COMMIT=$(git commit-tree "$TREE" -p HEAD -m "Full backup of the working folder, $(date '+%Y-%m-%d %H:%M')

Every file, gitignored ones included. Base: $(git rev-parse --short HEAD) ($(git rev-parse --abbrev-ref HEAD)).")
# Push to the URL, not the remote's name: by name git also records refs/remotes/<remote>/backup, which would point
# at objects this repo does not keep and break `git log --all`, `git gc` and `git fsck`.
git push --force "$URL" "$COMMIT:refs/heads/backup"
echo "backup: $COMMIT ($(git ls-tree -r "$TREE" | wc -l | tr -d ' ') files)"
