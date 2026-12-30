"""Unpack a Celeste packed atlas (.meta + N.data) into PNGs, filtered by path prefix.

usage: unpack_atlas.py [--pad] <Atlases dir> <AtlasName> <out dir> [prefix ...]
Output PNGs of packed atlases keep their full logical frame size (frameW x frameH) so offsets are preserved.
Atlases stored as a folder of loose .data images (Portraits, chapter art) become one PNG each.
Loose images are stored trimmed; <AtlasName>.meta holds each one's (x, y, w, h, fx, fy, fw, fh).
With --pad, each loose image is padded to (fw, fh) at (-fx, -fy), the way the game places it
(needed for the chapter-end layers). Without it, loose images stay trimmed, as the files are:
build_textboxes.py reads the trimmed textboxes and ships them that way.
"""
import struct, sys, os
from PIL import Image


def atlas_path(root, name):
    """Use slash or backslash separators, but never traverse a link or leave the atlas."""
    parts = name.replace('\\', '/').split('/')
    if any(p in ('', '.', '..') or ':' in p for p in parts):
        raise ValueError(f'invalid atlas path: {name}')
    path = os.path.join(os.path.realpath(root), *parts)
    if os.path.realpath(path) != path:
        raise ValueError(f'linked atlas path: {name}')
    return path


class R:
    def __init__(self, b):
        self.b, self.p = b, 0

    def i32(self):
        v = struct.unpack_from('<i', self.b, self.p)[0]; self.p += 4; return v

    def i16(self):
        v = struct.unpack_from('<h', self.b, self.p)[0]; self.p += 2; return v

    def s(self):
        n = shift = 0
        while True:
            c = self.b[self.p]; self.p += 1
            n |= (c & 0x7F) << shift; shift += 7
            if not c & 0x80:
                break
        v = self.b[self.p:self.p + n].decode('utf-8'); self.p += n; return v


def check_size(w, h):
    if w <= 0 or h <= 0 or (Image.MAX_IMAGE_PIXELS and w * h > Image.MAX_IMAGE_PIXELS):
        raise ValueError(f'invalid atlas size: {w}x{h}')


def read_data(path):
    with open(path, 'rb') as fh:
        b = fh.read()
    if len(b) < 9:
        raise ValueError(f'{path}: truncated atlas header')
    w, h = struct.unpack_from('<ii', b, 0)
    check_size(w, h)
    alpha = b[8] != 0
    p = 9
    # Even a transparent run takes two bytes and represents at most 255 pixels.
    if w * h > (len(b) - p) // (2 if alpha else 4) * 255:
        raise ValueError(f'{path}: truncated atlas data')
    out = bytearray(w * h * 4)
    o = 0
    n = len(out)
    while o < n:
        if p + (2 if alpha else 1) > len(b):
            raise ValueError(f'{path}: truncated pixel run')
        cnt = b[p]
        a = b[p + 1] if alpha else 255
        p += 2 if alpha else 1
        if not cnt or o + 4 * cnt > n:
            raise ValueError(f'{path}: invalid pixel run')
        if a:
            if p + 3 > len(b):
                raise ValueError(f'{path}: truncated pixel colour')
            bl, g, r = b[p], b[p + 1], b[p + 2]; p += 3
        else:
            bl = g = r = 0
        px = bytes((r, g, bl, a)) * cnt
        out[o:o + 4 * cnt] = px
        o += 4 * cnt
    return Image.frombytes('RGBA', (w, h), bytes(out))


def loose_frames(adir, name):
    """{path: (w, h, fx, fy, fw, fh)} from a loose atlas's .meta (paths use '/')."""
    with open(atlas_path(adir, name + '.meta'), 'rb') as fh:
        r = R(fh.read())
    r.i32(); r.s(); r.i32()
    out = {}
    for _ in range(r.i16()):
        r.s()
        for _ in range(r.i16()):
            path = r.s().replace('\\', '/')
            x, y, w, h, fx, fy, fw, fh = (r.i16() for _ in range(8))
            out[path] = (w, h, fx, fy, fw, fh)
    return out


def loose(root, outdir, prefixes, frames=None):
    n_out = 0
    for d, _, files in os.walk(root):
        for f in sorted(files):
            path = os.path.relpath(os.path.join(d, f), root).replace(os.sep, '/')
            if not f.endswith('.data') or (prefixes and not any(path.startswith(pp) for pp in prefixes)):
                continue
            dst = atlas_path(outdir, path[:-5] + '.png')
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            img = read_data(atlas_path(root, path))
            fr = frames.get(path[:-5]) if frames is not None else None
            if fr:
                w, h, fx, fy, fw, fh = fr
                if img.size != (w, h):
                    sys.exit(f'{path}: image is {img.size}, meta says {(w, h)}')
                if (fx, fy, fw, fh) != (0, 0, w, h):
                    check_size(fw, fh)
                    full = Image.new('RGBA', (fw, fh))
                    full.paste(img, (-fx, -fy))
                    img = full
            img.save(dst)
            n_out += 1
    print('wrote', n_out)


def main():
    args = sys.argv[1:]
    pad = '--pad' in args
    adir, name, outdir, *prefixes = [a for a in args if a != '--pad']
    folder = atlas_path(adir, name)
    if os.path.isdir(folder):  # loose images (Portraits, chapter art)
        return loose(folder, outdir, prefixes,
                     loose_frames(adir, name) if pad else None)
    with open(atlas_path(adir, name + '.meta'), 'rb') as fh:
        r = R(fh.read())
    r.i32(); r.s(); r.i32()
    count = r.i16()
    n_out = 0
    for _ in range(count):
        dname = r.s()
        sheet = None
        for _ in range(r.i16()):
            path = r.s().replace('\\', '/')
            x, y, w, h, fx, fy, fw, fh = (r.i16() for _ in range(8))
            if prefixes and not any(path.startswith(pp) for pp in prefixes):
                continue
            if sheet is None:
                sheet = read_data(atlas_path(adir, dname + '.data'))
            if min(x, y, w, h) < 0 or x + w > sheet.width or y + h > sheet.height:
                raise ValueError(f'{path}: frame outside sheet')
            check_size(fw, fh)
            img = Image.new('RGBA', (fw, fh))
            img.paste(sheet.crop((x, y, x + w, y + h)), (-fx, -fy))
            dst = atlas_path(outdir, path + '.png')
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            img.save(dst)
            n_out += 1
    print('wrote', n_out)


if __name__ == '__main__':
    main()
