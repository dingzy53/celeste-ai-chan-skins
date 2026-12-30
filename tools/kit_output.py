"""Build a kit before replacing its numbered attachments and prompts."""
from contextlib import contextmanager
from pathlib import Path
import os, re, tempfile


@contextmanager
def kit_output(folder):
    dest = Path(folder)
    if dest.is_symlink():
        raise ValueError(f'refusing linked kit directory: {dest}')
    dest.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=dest.parent) as tmp:
        yield tmp
        stage = Path(tmp)
        files = {p for p in stage.rglob('*') if p.is_file()}
        if not files:
            raise ValueError(f'no sheets generated for {dest}')
        # Never follow old sheet links. Check the whole job before replacing any files.
        for p in stage.rglob('*'):
            target = dest / p.relative_to(stage)
            if p.is_symlink() or target.is_symlink() or (target.exists() and p.is_dir() != target.is_dir()):
                raise ValueError(f'unsafe kit destination: {target}')
        sheets = {p.parent for p in files if p.name == 'prompt.txt'}
        for parent in {s.parent for s in sheets if s != stage}:
            existing = dest / parent.relative_to(stage)
            if not existing.exists():
                continue
            for old in existing.iterdir():
                if not old.is_symlink() and (old / 'prompt.txt').is_file() and parent / old.name not in sheets:
                    raise ValueError(f'other sheet in job: {old}. Use a separate job directory.')
        for p in files:
            target = dest / p.relative_to(stage)
            target.parent.mkdir(parents=True, exist_ok=True)
            os.replace(p, target)
        # An optional reference may no longer be needed. Don't leave it for the runner to send.
        for sheet in sheets or {stage}:
            for old in (dest / sheet.relative_to(stage)).iterdir():
                if (old.is_file() and re.fullmatch(r'\d+_.+\.(?:png|jpe?g|webp)', old.name, re.I)
                        and sheet / old.name not in files):
                    old.unlink()
