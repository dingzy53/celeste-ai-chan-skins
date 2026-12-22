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


def read_data(path):
    with open(path, 'rb') as fh:
        b = fh.read()
    w, h = struct.unpack_from('<ii', b, 0)
    alpha = b[8] != 0
    p = 9
    out = bytearray(w * h * 4)
    o = 0
    n = len(out)
    while o < n:
        cnt = b[p]; p += 1
        if alpha:
            a = b[p]; p += 1
            if a > 0:
                bl, g, r = b[p], b[p + 1], b[p + 2]; p += 3
            else:
                bl = g = r = 0
        else:
            bl, g, r = b[p], b[p + 1], b[p + 2]; p += 3; a = 255
        px = bytes((r, g, bl, a)) * cnt
        out[o:o + 4 * cnt] = px
        o += 4 * cnt
    return Image.frombytes('RGBA', (w, h), bytes(out))


def loose_frames(adir, name):
    """{path: (w, h, fx, fy, fw, fh)} from a loose atlas's .meta (paths use '/')."""
    with open(os.path.join(adir, name + '.meta'), 'rb') as fh:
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
            dst = os.path.join(outdir, path[:-5] + '.png')
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            img = read_data(os.path.join(d, f))
            fr = frames.get(path[:-5]) if frames is not None else None
            if fr:
                w, h, fx, fy, fw, fh = fr
                if img.size != (w, h):
                    sys.exit(f'{path}: image is {img.size}, meta says {(w, h)}')
                if (fx, fy, fw, fh) != (0, 0, w, h):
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
    if os.path.isdir(os.path.join(adir, name)):  # loose images (Portraits, chapter art)
        return loose(os.path.join(adir, name), outdir, prefixes,
                     loose_frames(adir, name) if pad else None)
    with open(os.path.join(adir, name + '.meta'), 'rb') as fh:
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
                sheet = read_data(os.path.join(adir, dname + '.data'))
            img = Image.new('RGBA', (fw, fh))
            img.paste(sheet.crop((x, y, x + w, y + h)), (-fx, -fy))
            dst = os.path.join(outdir, path + '.png')
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            img.save(dst)
            n_out += 1
    print('wrote', n_out)


if __name__ == '__main__':
    main()
