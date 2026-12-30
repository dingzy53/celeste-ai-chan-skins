"""Turn extracted vanilla player frames into maid whale-chan frames.

usage: build_skin.py <vanilla characters dir> <vanilla Sprites.xml> <mod root>

Every vanilla frame is converted 1:1 (same size, same origin, same frame count), so
animation timing and per-frame hair offsets stay identical to vanilla -> no jitter.
Details that sit on the head (maid headdress) are placed from the vanilla per-frame
hair metadata, so they follow the head exactly like the hair does.
"""
import os, sys, shutil
import xml.etree.ElementTree as ET
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frame_output import frame_output  # noqa: E402

OUTLINE = (4, 0, 0, 255)


def rgb(c):
    return ((c >> 16) & 255, (c >> 8) & 255, c & 255)


# vanilla colour -> maid whale-chan colour
PALETTE = {
    0x5b6ee1: 0xf6f7ff,  # shirt light   -> white apron / collar
    0x3f3f74: 0x2a2f63,  # shirt dark    -> navy maid dress
    0x873724: 0x33397a,  # brown (pants/backpack) -> navy skirt
    0x45283c: 0x1c1f45,  # dark brown    -> dark navy
    0x5a1a1a: 0x1c1f45,
    0x2a140e: 0x14162f,
    0x331e16: 0x14162f,
    0x702c1c: 0x2a2f63,
    0x677788: 0xf6f7ff,  # bedroll grey  -> big white apron bow on the back
    0x42505f: 0xb8c2e8,
    0xac3232: 0x34509f,  # baked-in red hair (cutscene frames) -> navy hair
    0xdf7126: 0x4a7fe0,
    0xce4d00: 0x34509f,
    0xff6def: 0x34509f,  # 2-dash pink hair (player_no_backpack/bubble) -> navy hair
    0xab1cb2: 0x1c1f45,
}
WHITE = rgb(0xf6f7ff)
SOCK_SHADE = rgb(0xc3c9ea)
SHOE = rgb(0x1a1b2e)
SHOE_HI = rgb(0x3a3d66)

TAIL = rgb(0x30428f)
TAIL_BELLY = rgb(0x8fb4ff)
TAIL_FLUKE = rgb(0x243272)

# anims that get no tail / clothing tweaks (death bursts, feather, bubbles, cutscene props)
NO_TAIL = ('death_h', 'deadside', 'deadup', 'deaddown', 'starFly', 'startStarFly',
           'startStarFlyWhite', 'starMorph', 'bubble', 'levelUp', 'sweat', 'tentacle',
           'sleep', 'wakeUp', 'halfWakeUp', 'fallPose', 'faint', 'roll', 'sitDown',
           'hug', 'shaking', 'carrytheo_collapse', 'edge_back', 'bigfall', 'Swim')
NO_SHOES = NO_TAIL + ('dash', 'dreamDash', 'climb', 'slide', 'flip', 'launch', 'swim',
                      'spin', 'launchRecover', 'dangling', 'tired')


def load_hair_meta(sprites_xml):
    """{folder: {anim_path: [(x, y) | None, ...]}} from vanilla Sprites.xml."""
    root = ET.parse(sprites_xml).getroot()
    out = {}
    for tag, folder in (('player', 'player'), ('player_no_backpack', 'player_no_backpack')):
        el = root.find(tag)
        meta = {}
        for fr in el.find('Metadata').findall('Frames'):
            hair = fr.get('hair', '')
            if not hair:
                continue
            vals = []
            for h in hair.split('|'):
                h = h.strip()
                if h == 'x':
                    vals.append(None)
                    continue
                xy = h.split(':')[0]
                x, y = (int(v) for v in xy.split(','))
                vals.append((x, y))
            meta[fr.get('path')] = vals
        out[folder] = meta
    out['player_no_backpack'] = {**out['player'], **out['player_no_backpack']}
    return out


def recolor(im):
    px = im.load()
    w, h = im.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a:
                k = (r << 16) | (g << 8) | b
                if k in PALETTE:
                    px[x, y] = rgb(PALETTE[k]) + (a,)
    return im


def opaque_map(im):
    px = im.load()
    w, h = im.size
    return [[px[x, y][3] > 0 for x in range(w)] for y in range(h)]


def legs(im):
    """Standing frames: bottom row = black mary-janes, row above = white stockings."""
    px = im.load()
    w, h = im.size
    op = opaque_map(im)
    rows = [y for y in range(h) if any(op[y])]
    if not rows:
        return
    bottom = rows[-1]
    skirt, dark, skin = rgb(0x33397a), rgb(0x1c1f45), (0xd9, 0xa0, 0x66)
    for x in range(w):
        c = px[x, bottom][:3]
        if c in (skirt, dark):
            px[x, bottom] = SHOE + (255,)
        elif c == skin:
            px[x, bottom] = SHOE_HI + (255,)
        c = px[x, bottom - 1][:3]
        if c == skirt:
            px[x, bottom - 1] = WHITE + (255,)
        elif c == dark:
            px[x, bottom - 1] = SOCK_SHADE + (255,)


def put(px, op, w, h, pts, placed, overwrite_body=False):
    for x, y, col in pts:
        if 0 <= x < w and 0 <= y < h and (overwrite_body or not op[y][x]):
            px[x, y] = col + (255,)
            placed.add((x, y))


def outline(px, op, w, h, placed):
    for (x, y) in list(placed):
        for nx, ny in ((x + 1, y), (x - 1, y), (x, y + 1), (x, y - 1)):
            if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in placed and not op[ny][nx]:
                px[nx, ny] = OUTLINE


def add_tail(im, idx):
    """Short whale tail behind the hips; the fluke bobs 1px every 2 frames."""
    px = im.load()
    w, h = im.size
    op = opaque_map(im)
    rows = [y for y in range(h) if any(op[y])]
    if not rows or rows[-1] - rows[0] < 6:
        return
    hip = rows[-1] - 3
    xs = [x for x in range(w) if op[hip][x]]
    if not xs:
        return
    ax, ay = xs[0] - 1, hip
    f = -1 if (idx // 2) % 2 else 0
    pts = [
        (ax, ay, TAIL), (ax - 1, ay, TAIL), (ax - 1, ay + 1, TAIL_BELLY),
        (ax - 2, ay + f, TAIL_FLUKE), (ax - 3, ay - 1 + f, TAIL_FLUKE),
        (ax - 2, ay + 1 + f, TAIL_FLUKE), (ax - 3, ay + 2 + f, TAIL_FLUKE),
    ]
    placed = set()
    put(px, op, w, h, pts, placed)
    outline(px, op, w, h, placed)


# Maid headdress, drawn in the body frame relative to the hair anchor
# (anchor = origin(16,32) + (0,-9) + hairOffset). Body renders over the bangs, so
# it stays white instead of being tinted with the dash colour.
HEADDRESS = [(-1, -6), (0, -6), (1, -6), (-2, -5), (-1, -5), (0, -5), (1, -5), (2, -5)]


def add_headdress(im, hair):
    if hair is None:
        return
    px = im.load()
    w, h = im.size
    op = opaque_map(im)
    ax, ay = 16 + hair[0], 23 + hair[1]
    pts = [(ax + dx, ay + dy, WHITE) for dx, dy in HEADDRESS]
    placed = set()
    put(px, op, w, h, pts, placed, overwrite_body=True)
    # outline only above/around, never into the face
    for (x, y) in list(placed):
        for nx, ny in ((x, y - 1), (x - 1, y), (x + 1, y)):
            if 0 <= nx < w and 0 <= ny < h and (nx, ny) not in placed and not op[ny][nx]:
                px[nx, ny] = OUTLINE


def split_name(fname):
    base = os.path.splitext(fname)[0]
    a = base.rstrip('0123456789')
    return a, int(base[len(a):] or 0)


def convert_dir(src, dst, meta, fallback=None):
    names = {}
    for root, dirs, files in os.walk(src):
        dirs[:] = [d for d in dirs if not d.startswith('.')]
        for f in files:
            if f.endswith('.png') and not f.startswith('.'):
                rel = os.path.relpath(os.path.join(root, f), src)
                names[rel] = os.path.join(root, f)
    if fallback:  # anims vanilla keeps only in player/: copy them so the skin never shows Madeline
        have = {split_name(os.path.basename(r))[0] for r in names}
        for root, dirs, files in os.walk(fallback):
            dirs[:] = [d for d in dirs if not d.startswith('.')]
            for f in files:
                rel = os.path.relpath(os.path.join(root, f), fallback)
                if f.endswith('.png') and not f.startswith('.') and rel not in names and split_name(f)[0] not in have:
                    names[rel] = os.path.join(root, f)
    n = 0
    for rel, path in sorted(names.items()):
        a, i = split_name(os.path.basename(rel))
        top = rel.split('/')[0]
        if a in ('bangs', 'hair'):
            continue
        im = recolor(Image.open(path).convert('RGBA'))
        if '/' not in rel and im.size == (32, 32):
            if a not in NO_SHOES:
                legs(im)
            if a not in NO_TAIL:
                add_tail(im, i)
            hm = meta.get(a)
            if hm and i < len(hm):
                add_headdress(im, hm[i])
        out = os.path.join(dst, rel)
        os.makedirs(os.path.dirname(out), exist_ok=True)
        im.save(out)
        n += 1
    return n


# bangs: 14x13 canvas, vanilla bangs pasted at (2,3) -> BangsOrigin 7,8.
# Bangs are tinted by the dash colour: 'w' = full tint, 'g' = shaded tint.
FIN = {(2, 6): 'g', (1, 6): 'w', (1, 7): 'w', (0, 7): 'g', (1, 8): 'g', (2, 7): 'g', (0, 8): 'g'}
# ahoge sticks up above the maid headdress
AHOGE = {(7, 1): 'w', (8, 0): 'w', (9, 0): 'w', (9, 1): 'w', (7, 2): 'w'}


def make_bangs(src_dir, dst_dir):
    for i in range(3):
        b = Image.open(os.path.join(src_dir, f'bangs0{i}.png')).convert('RGBA')
        c = Image.new('RGBA', (14, 13))
        c.paste(b, (2, 3))
        px = c.load()
        for (x, y), t in {**FIN, **AHOGE}.items():
            if i == 2 and (x, y) in AHOGE:   # bangs02 sits one px further left in vanilla
                x -= 1
            px[x, y] = (255, 255, 255, 255) if t == 'w' else (134, 134, 134, 255)
        c.save(os.path.join(dst_dir, f'bangs0{i}.png'))
    shutil.copy(os.path.join(src_dir, 'hair00.png'), os.path.join(dst_dir, 'hair00.png'))


def main():
    van, sprites_xml, mod = sys.argv[1:]
    meta = load_hair_meta(sprites_xml)
    gp = os.path.join(mod, 'Graphics', 'Atlases', 'Gameplay', 'DeepSeekChan')
    with frame_output(gp, ('player', 'player_NB')) as stage:
        player = os.path.join(van, 'player')
        for sub, name in [('player', 'player'), ('player_NB', 'player_no_backpack')]:
            src, dst = os.path.join(van, name), os.path.join(stage, sub)
            if not os.path.isdir(src):
                raise FileNotFoundError(src)
            count = convert_dir(src, dst, meta[name], fallback=player if sub == 'player_NB' else None)
            if not count:
                raise ValueError(f'no player frames in {src}')
            make_bangs(player, dst)
            print(sub, count)


if __name__ == '__main__':
    main()
