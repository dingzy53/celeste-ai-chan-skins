"""Copy the tracked public files for make_public_repo.sh."""
import os, re, shutil, subprocess, sys
from pathlib import Path

PRIVATE = re.compile(
    r'(^|/)nanobanana_state\.json$|^tools/nano_banana/(run\.lock$|jobs/|logs/|evidence/)'
    r'|^archive/|^docs/.*_kit/.*\.(png|gif|jpg|jpeg|webp)$|^docs/[^/]+\.(png|gif)$'
    r'|^TODO\.md$|^docs/(PUBLISHING|RELEASE_REQUIREMENTS|IMAGE_INVENTORY)\.md$',
    re.IGNORECASE | re.DOTALL)


def tracked(root):
    names = subprocess.check_output(['git', 'ls-files', '-z'], cwd=root)
    return [Path(os.fsdecode(p)) for p in names.split(b'\0') if p]


def check_path(root, path):
    if path.resolve() != path or not path.is_relative_to(root):
        raise SystemExit(f'unsafe path or symlink: {path}')


def export(dest, archive):
    src = Path.cwd()
    if archive and (archive.is_relative_to(dest) or dest.is_relative_to(archive)):
        raise SystemExit('keep the archive separate from the public folder')
    files = []
    count = 0
    for name in tracked(src):
        private = PRIVATE.search(name.as_posix())
        root = archive if private else dest
        if root is None:
            continue
        check_path(src, src / name)
        check_path(root, root / name)
        if not (src / name).is_file():
            raise SystemExit(f'not a regular tracked file: {name}')
        files.append((name, root / name))
        count += bool(private)
    dest.mkdir(parents=True)
    for name, target in files:
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(name, target)
    if archive:
        print(f'archive: {count} files -> {archive}')


if __name__ == '__main__':
    export(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve() if sys.argv[2] else None)
