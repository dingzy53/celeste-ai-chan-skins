"""Stage a complete set of frames before removing obsolete PNGs from a managed folder."""
from contextlib import contextmanager
from pathlib import Path
import os, tempfile


@contextmanager
def frame_output(folder, subdirs=('.',)):
    dest = Path(folder)
    if dest.is_symlink() or any((dest / d).is_symlink() for d in subdirs):
        raise ValueError(f'linked output folder: {dest}')
    dest.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        yield tmp
        stage = Path(tmp)
        files = set()
        for p in stage.rglob('*'):
            rel = p.relative_to(stage)
            target = dest / rel
            if p.is_symlink() or target.is_symlink() or (target.exists() and p.is_dir() != target.is_dir()):
                raise ValueError(f'unsafe frame destination: {target}')
            if p.is_file():
                files.add(rel)
        if not any(p.suffix == '.png' for p in files):
            raise ValueError(f'no frames built for {dest}')
        stale = {p for d in subdirs for p in (dest / d).rglob('*.png')
                 if p.is_file() and not p.is_symlink() and not (stage / p.relative_to(dest)).exists()}
        for rel in files:
            (dest / rel).parent.mkdir(parents=True, exist_ok=True)
            os.replace(stage / rel, dest / rel)
        for p in stale:
            p.unlink()
