"""Read the mod's data the way Celeste, Everest and Skin Mod Helper Plus do, without the game.

Shared by check_mod.py (static checks), render_anims.py (offline previews) and ingame_test.py.
  - Atlas: case-insensitive png index over atlas roots (mod first, then vanilla), with
    Monocle's GetAtlasSubtextures numbering rule.
  - load_bank / resolve: Sprites.xml / Portraits.xml banks, including copy="…" and hair Metadata.
  - read_yaml: the small YAML subset our configs use (no PyYAML needed).
  - read_dialog: Celeste dialog .txt files (KEY= value, # comments, continuation lines).
"""
import os, re
import xml.etree.ElementTree as ET

ROOT = os.path.normpath(os.path.join(os.path.dirname(__file__), '..'))
MOD = os.path.join(ROOT, 'mod')
VANILLA = os.path.join(ROOT, 'vanilla')
GAMEPLAY = 'Graphics/Atlases/Gameplay'
PORTRAITS = 'Graphics/Atlases/Portraits'


# ---------------------------------------------------------------- atlas

def image_files(folder, extensions=('.png',)):
    """Skip hidden Finder metadata, directories and links when collecting image inputs."""
    with os.scandir(folder) as files:
        return sorted(f.name for f in files if not f.name.startswith('.') and
                      f.name.lower().endswith(extensions) and f.is_file(follow_symlinks=False))


class Atlas:
    """png files under roots, keyed by lowercase atlas path without extension. Earlier roots win."""

    def __init__(self, *roots):
        self.roots = [r for r in roots if r and os.path.isdir(r)]
        self.files = {}
        self.origin = {}
        for r in reversed(self.roots):
            for dp, _, fn in os.walk(r):
                for f in fn:
                    if f.lower().endswith('.png') and not os.path.islink(os.path.join(dp, f)):
                        full = os.path.join(dp, f)
                        key = os.path.relpath(full, r)[:-4].replace(os.sep, '/').lower()
                        self.files[key] = full
                        self.origin[key] = r

    def get(self, key):
        return self.files.get(key.lower())

    def at(self, key, index):
        """Monocle Atlas.GetAtlasSubtextureFromAtlasAt."""
        key = key.lower()
        if index == 0 and key in self.files:
            return self.files[key]
        text = str(index)
        n = len(text)
        while len(text) < n + 6:
            if key + text in self.files:
                return self.files[key + text]
            text = '0' + text
        return None

    def frames(self, key):
        """Monocle Atlas.GetAtlasSubtextures: index 0, 1, 2, … until the first gap."""
        out = []
        while True:
            f = self.at(key, len(out))
            if f is None:
                return out
            out.append(f)


# ---------------------------------------------------------------- sprite banks

def parse_frames(s):
    """Calc.ReadCSVIntWithTricks: '0-9', '188-182', '42*10', '0,2*2,3'."""
    out = []
    for part in s.split(','):
        part = part.strip()
        if not part:
            continue
        if '*' in part:
            v, n = part.split('*')
            out += [int(v)] * int(n)
        elif '-' in part[1:]:
            a, b = part.split('-', 1) if not part.startswith('-') else part[1:].split('-', 1)
            a, b = int(a), int(b)
            out += list(range(a, b + 1)) if a <= b else list(range(a, b - 1, -1))
        else:
            out.append(int(part))
    return out


def parse_hair(s):
    """'x,y:bangsFrame|x|…' -> [(x, y, frame) or None]."""
    out = []
    for h in s.split('|'):
        h = h.strip()
        if h in ('', 'x'):
            out.append(None)
            continue
        xy, _, fr = h.partition(':')
        x, y = (int(v) for v in xy.split(','))
        out.append((x, y, int(fr) if fr else 0))
    return out


class Anim:
    def __init__(self, el, base):
        self.id = el.get('id')
        self.loop = el.tag == 'Loop'
        self.path = el.get('path', '')
        self.key = base + self.path
        self.delay = float(el.get('delay', '0') or 0)
        f = el.get('frames')
        self.frames = parse_frames(f) if f else None
        self.goto = el.get('goto')


class SpriteDef:
    """One sprite after copy resolution: path, origin rule, anims {id: Anim}, hair meta {key: list}."""

    def __init__(self, sid):
        self.id = sid
        self.path = ''
        self.start = None
        self.origin = None  # ('origin', x, y) | ('justify', jx, jy)
        self.anims = {}
        self.hair = {}
        self.hair_src = {}  # key -> source label ('copy:player' when inherited from vanilla)
        self.attrs = {}
        self.sources = []  # (file, element id) chain, for messages

    def add(self, el, path_override=None, src=''):
        path = el.get('path') if path_override is None else path_override
        if path is None:
            path = self.path
        self.path = path
        self.sources.append(src)
        for k, v in el.attrib.items():
            if k not in ('copy', 'path'):
                self.attrs[k] = v
        self.start = el.get('start', self.start)
        for c in el:
            if c.tag == 'Origin':
                self.origin = ('origin', float(c.get('x', 0)), float(c.get('y', 0)))
            elif c.tag == 'Justify':
                self.origin = ('justify', float(c.get('x', 0)), float(c.get('y', 0)))
            elif c.tag == 'Center':
                self.origin = ('justify', 0.5, 0.5)
            elif c.tag in ('Anim', 'Loop'):
                a = Anim(c, path)
                self.anims[a.id] = a
            elif c.tag == 'Metadata':
                for fr in c.findall('Frames'):
                    if fr.get('hair') is not None:
                        k = (path + fr.get('path', '')).lower()
                        self.hair[k] = parse_hair(fr.get('hair'))
                        self.hair_src[k] = src

    def anchor(self, w, h):
        """Pixel origin of a w×h frame (feet / centre), as Sprite.Justify / Origin do."""
        if not self.origin:
            return 0.0, 0.0
        kind, x, y = self.origin
        return (x, y) if kind == 'origin' else (w * x, h * y)


def load_bank(path):
    """{id: Element} of a Sprites.xml-style file (root <Sprites>)."""
    root = ET.parse(path).getroot()
    return root, {el.tag: el for el in root if isinstance(el.tag, str)}


def resolve(sid, bank, fallback=None, src=''):
    """SpriteBank semantics: copy="X" adds X's children with this path, then this element's own."""
    el = bank.get(sid)
    if el is None:
        return None
    sd = SpriteDef(sid)
    _add_chain(sd, el, bank, fallback, None, src)
    return sd


def _add_chain(sd, el, bank, fallback, path, src):
    """The copied source is added under the copying sprite's path, so its hair metadata moves too."""
    chain, seen = [], set()
    while True:
        if el in seen:
            raise ValueError(f'{sd.id}: copy cycle at {el.tag}')
        seen.add(el)
        chain.append((el, path, src))
        copy = el.get('copy')
        if not copy:
            break
        if copy not in bank:
            bank = fallback
        if not bank or copy not in bank:
            raise KeyError(f'{el.tag}: copy target "{copy}" not found')
        if path is None:
            path = el.get('path')
        el, src = bank[copy], 'copy:' + copy
    for entry in reversed(chain):
        sd.add(*entry)


# ---------------------------------------------------------------- yaml subset

def _scalar(v):
    v = v.strip()
    if v in ('{}',):
        return {}
    if v in ('[]',):
        return []
    if v and v[0] in '"\'':
        if len(v) < 2 or v[-1] != v[0]:
            raise ValueError('unterminated quoted value')
        return v[1:-1]
    if v in ('true', 'True'):
        return True
    if v in ('false', 'False'):
        return False
    if re.fullmatch(r'-?\d+', v):
        return int(v)
    if re.fullmatch(r'-?\d*\.\d+', v):
        return float(v)
    return v


def _strip_comment(line):
    q = None
    for i, ch in enumerate(line):
        if q:
            if ch == q:
                q = None
        elif ch in '"\'':
            q = ch
        elif ch == '#' and (i == 0 or line[i - 1] in ' \t'):
            return line[:i].rstrip()
    return line.rstrip()


def read_yaml(path):
    """Block mappings, block sequences, scalars and empty {} / [] — enough for everest.yaml,
    SkinModHelperConfig.yaml and HairConfig.yaml."""
    lines = []
    with open(path, encoding='utf-8-sig') as fh:
        text = fh.read().splitlines()
    for raw in text:
        s = _strip_comment(raw.rstrip('\n'))
        if s.strip():
            lines.append((len(s) - len(s.lstrip(' ')), s.strip()))
    pos = 0

    def block(indent):
        nonlocal pos
        if pos >= len(lines):
            return None
        if lines[pos][1].startswith('- ') or lines[pos][1] == '-':
            out = []
            while (pos < len(lines) and lines[pos][0] == indent
                   and (lines[pos][1].startswith('- ') or lines[pos][1] == '-')):
                rest = lines[pos][1][1:].strip()
                if not rest:
                    pos += 1
                    out.append(block(lines[pos][0]) if pos < len(lines) and lines[pos][0] > indent else None)
                elif re.match(r'^[^:]+:(\s|$)', rest) and not rest[0] in '"\'':
                    # mapping that starts on the dash line: treat dash column + 2 as its indent
                    lines[pos] = (indent + 2, rest)
                    out.append(mapping(indent + 2))
                else:
                    pos += 1
                    out.append(_scalar(rest))
            return out
        return mapping(indent)

    def mapping(indent):
        nonlocal pos
        out = {}
        while pos < len(lines) and lines[pos][0] == indent and not lines[pos][1].startswith('- '):
            k, sep, v = lines[pos][1].partition(':')
            if not sep or not k.strip():
                raise ValueError(f'{path}: expected a mapping entry')
            k = _scalar(k)
            if k in out:
                raise ValueError(f'{path}: duplicate key {k}')
            pos += 1
            if v.strip():
                out[k] = _scalar(v)
            elif pos < len(lines) and (lines[pos][0] > indent or
                                       (lines[pos][0] == indent and lines[pos][1].startswith('- '))):
                out[k] = block(lines[pos][0])
            else:
                out[k] = None
        return out

    result = block(lines[0][0]) if lines else None
    if pos != len(lines):
        raise ValueError(f'{path}: unexpected indentation or trailing data')
    return result


# ---------------------------------------------------------------- dialog

KEY_RE = re.compile(r'^\s*([A-Za-z0-9_]+)=(.*)$')   # Everest: no space before =


def read_dialog(path):
    """{KEY: (line_no, value)} and a list of duplicate keys."""
    out, dups, key = {}, [], None
    with open(path, encoding='utf-8-sig') as fh:
        text = fh.read().splitlines()
    for n, raw in enumerate(text, 1):
        line = raw.rstrip('\n')
        if line.strip().startswith('#'):
            continue
        m = KEY_RE.match(line)
        if m:
            key = m.group(1)
            if key in out:
                dups.append((key, n))
            out[key] = (n, m.group(2).strip())
        elif key and line.strip():
            ln, v = out[key]
            out[key] = (ln, v + '\n' + line.strip())
    return out, dups


def find_dialog(folder, name):
    """Case-insensitive file lookup (vanilla ships english.txt; mods may write English.txt)."""
    for f in os.listdir(folder):
        if f.lower() == name.lower():
            return os.path.join(folder, f)
    return None


# ---------------------------------------------------------------- maps

def read_map(path):
    """Celeste BinaryPacker .bin -> {room name (no lvl_ prefix): {'width', 'height', 'entities': [(name, attrs)]}}."""
    import struct
    with open(path, 'rb') as fh:
        b = fh.read()
    p = 0

    def u8():
        nonlocal p
        p += 1
        return b[p - 1]

    def i16():
        nonlocal p
        p += 2
        return struct.unpack_from('<h', b, p - 2)[0]

    def i32():
        nonlocal p
        p += 4
        return struct.unpack_from('<i', b, p - 4)[0]

    def f32():
        nonlocal p
        p += 4
        return struct.unpack_from('<f', b, p - 4)[0]

    def s():
        nonlocal p
        n = sh = 0
        while True:
            c = b[p]
            p += 1
            n |= (c & 0x7f) << sh
            sh += 7
            if not c & 0x80:
                break
        p += n
        return b[p - n:p].decode('utf-8', 'replace')

    s(); s()
    look = [s() for _ in range(i16())]
    rooms = {}

    def walk(room):
        nonlocal p
        name = look[i16()]
        attrs = {}
        for _ in range(u8()):
            k, t = look[i16()], u8()
            if t == 0:
                v = bool(u8())
            elif t == 1:
                v = u8()
            elif t == 2:
                v = i16()
            elif t == 3:
                v = i32()
            elif t == 4:
                v = f32()
            elif t == 5:
                v = look[i16()]
            elif t == 6:
                v = s()
            else:
                n = i16()
                p += n
                v = '<rle>'
            attrs[k] = v
        if name == 'level':
            room = str(attrs.get('name', ''))
            room = room[4:] if room.startswith('lvl_') else room
            rooms[room] = {'width': attrs.get('width'), 'height': attrs.get('height'), 'entities': []}
        elif room is not None:
            rooms[room]['entities'].append((name, attrs))
        for _ in range(i16()):
            walk(room)

    walk(None)
    return rooms


FONTS = {   # first that exists: macOS, Linux, Windows
    'sans': ['/System/Library/Fonts/Supplemental/Arial.ttf', '/System/Library/Fonts/Helvetica.ttc',
             '/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf', '/usr/share/fonts/dejavu-sans-fonts/DejaVuSans.ttf',
             'C:/Windows/Fonts/arial.ttf'],
    'cjk': ['/System/Library/Fonts/PingFang.ttc', '/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc',
            '/usr/share/fonts/google-noto-cjk/NotoSansCJK-Regular.ttc', 'C:/Windows/Fonts/msyh.ttc'],
}


def font(size, kind='sans'):
    """A TrueType font for labels on guide sheets and mockups, on any OS (Pillow's own font last)."""
    from PIL import ImageFont
    for p in FONTS[kind]:
        if os.path.exists(p):
            return ImageFont.truetype(p, size)
    return ImageFont.load_default(size)
