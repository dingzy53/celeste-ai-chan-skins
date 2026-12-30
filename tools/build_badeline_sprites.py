"""Turn vanilla Badeline's in-game frames into Proxy-chan or Harness-chan frames.

usage: build_badeline_sprites.py <vanilla characters dir> <vanilla Sprites.xml> <mod root> [built dir] [--badeline=hc|px]

--badeline picks who she becomes. Use hc for Harness-chan (black and red) or px for Proxy-chan, the default
(DeepSeek-chan disguised as Claude-chan: orange hair, black dress, a black bow tie with a sunflower
brooch and a sunflower on the headdress, but DeepSeek-chan's blue eyes, fins, inner locks and tail;
see PROXY below).

With [built dir] (portrait_kit/sprites/built, written by build_player_sprites.py), every frame
DeepSeek-chan's Nano Banana redraw covers is taken from there instead: player/<name>.png for the
poses Badeline shares with Madeline, badeline/<name>.png for her own animations (laugh, angry,
boost, frontedge). Those are recoloured with REDRAW below; the rest keep the vanilla recolour.

Badeline's frames are Madeline's poses in her own palette (measured pixel by pixel on the
frames both share: her 47365d is Madeline's shirt 5b6ee1, 23152e her trousers 873724, ...).
So the DeepSeek-chan recipe from build_skin.py carries over 1:1: the same maid apron, maid
headdress, whale tail and shoes in the chosen palette. Frame sizes, counts and the hair
metadata stay vanilla, so every animation and the game-drawn hair line up exactly.

The game draws Badeline's hair (purple). skinConfig/HairConfig.yaml in her texture folder
makes it orange with blue tips for Proxy-chan or black with grey tips for Harness-chan.
The bangs are DeepSeek-chan's (whale fins + ahoge).

Writes mod/Graphics/Atlases/Gameplay/DeepSeekChan/badeline/ and the `badeline` block of
mod/Graphics/DeepSeekChan/xml/Sprites.xml (vanilla block, only path= changed). That file sits
under OtherSprite_Path, so she changes only while the DeepSeek-chan player skin is on.
"""
import os, re, sys, shutil
import xml.etree.ElementTree as ET
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frame_output import frame_output  # noqa: E402
import build_skin as bs
from celeste_data import image_files


def rgb(c):
    return ((c >> 16) & 255, (c >> 8) & 255, c & 255)


DRESS = 0x3a2430      # black maid dress (warm, so it still reads against the 040000 outline)
SKIRT = 0x2c1a24
DARK = 0x1a0f15
SKIN, SKIN_SH = 0xf6dccf, 0xd8a898
# Badeline colour -> Harness-chan colour (comment: the Madeline colour it stands for)
PALETTE = {
    0x47365d: 0xf6f7ff,  # shirt light 5b6ee1 -> white apron
    0x2f263e: DRESS,     # shirt dark 3f3f74  -> black dress
    0x7d3030: DRESS,     # shirt dark (some cutscene frames)
    0x23152e: SKIRT,     # trousers 873724    -> black skirt
    0x45283c: DARK,      # dark 45283c
    0x702c1c: DRESS,
    0xe4e2e1: SKIN,      # her grey skin eec39a -> fair skin like the portraits
    0x858382: SKIN_SH,   # skin shade d9a066
    0x672141: 0x2e2633,  # baked-in hair ac3232 (sleep, cutscenes) -> black hair
    0x3e1139: 0x17121b,  # hair shade 5a1a1a
    0x677788: 0xf6f7ff,  # grey 677788 -> white apron bow, like DeepSeek-chan
    0x42505f: 0xb8b4c4,
    0xe44444: 0xe5373f,  # glowing eyes -> Harness-chan red
}
WHITE = rgb(0xf6f7ff)
SOCK_SHADE = rgb(0xc9c3cf)
SHOE = rgb(0x120a0e)
SHOE_HI = rgb(0x4a3440)

# black whale tail with a grey belly, like her hair tips
bs.TAIL, bs.TAIL_BELLY, bs.TAIL_FLUKE = rgb(0x2e2633), rgb(0x8a8494), rgb(0x17121b)
bs.WHITE = WHITE

HAIR_CONFIG = """# Harness-chan: black hair with grey wavy tips (portraits), whatever the dash count.
# bangs textures are DeepSeek-chan's 14x13 ones (whale fins + ahoge); vanilla bangs sit at (2,3)
BangsOrigin: 7, 8
HairAttrWithDashes:
""" + ''.join(f"""- Dashes: {d}
  Color: "2E2633"
  Length: 6
  Scale: 1, 0.4
  SegmentAttrs:
  - Segment: -1
    Color: "8A8494"
  - Segment: -2
    Color: "5C5666"
""" for d in range(3))


def hair_meta(sprites_xml, tag):
    el = ET.parse(sprites_xml).getroot().find(tag)
    meta = {}
    for fr in el.find('Metadata').findall('Frames'):
        vals = []
        for h in fr.get('hair', '').split('|'):
            h = h.strip()
            if not h or h == 'x':
                vals.append(None)
                continue
            x, y = (int(v) for v in h.split(':')[0].split(','))
            vals.append((x, y))
        meta[fr.get('path')] = vals
    return meta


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


# DeepSeek-chan redraw colour -> Harness-chan colour (frames from build_player_sprites.py)
REDRAW = {
    0x34509f: 0x2e2633,  # navy hair -> black hair
    0x243272: 0x17121b,  # hair shade
    0x30428f: 0x5c5666,  # hair / tail mid blue -> dark grey
    0x33397a: 0x3a3344,
    0x8fb4ff: 0xc9c3d6,  # light blue (hair tips, apron shade, socks) -> grey lavender
    0x2a2f63: DRESS,     # navy dress -> black dress
    0x3a3d66: 0x4a3440,
    0x1c1f45: DARK,      # dark navy (eyes, shoes); eyes next to skin become red below
    0xf4b88d: SKIN, 0xeec39a: SKIN,
    0xebad84: 0xe8c4b4, 0xd9a066: SKIN_SH,
}
EYE = rgb(0xe5373f)     # set by use()


# every skin tone of the DeepSeek-chan redraw (face search for eyes, bow and headdress)
REDRAW_SKIN = (0xf4b88d, 0xeec39a, 0xebad84, 0xf0b489)   # not the shades: they sit above the eyes


def recolor_redraw(im):
    px = im.load()
    w, h = im.size
    skin = {rgb(c) for c in REDRAW_SKIN}
    eyes = []
    face = [y for y in range(h) for x in range(w) if px[x, y][3] and px[x, y][:3] in skin]
    face = range(min(face), min(min(face) + 5, h)) if face else range(0)     # eyes sit in the top rows of skin
    for y in face:
        for x in range(w):
            r, g, b, a = px[x, y]
            if not a:
                continue
            if (r, g, b) == rgb(0x1c1f45) and sum(
                    0 <= x + dx < w and 0 <= y + dy < h and px[x + dx, y + dy][:3] in skin
                    and px[x + dx, y + dy][3] > 0 for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))) >= 2:
                eyes.append((x, y))
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            k = (r << 16) | (g << 8) | b
            if a and k in REDRAW:
                px[x, y] = rgb(REDRAW[k]) + (a,)
    for x, y in eyes:
        px[x, y] = EYE + (255,)
    if PROFILE is PROXY:
        sunflowers(im)
        tail = {rgb(c) for c in PROFILE['TAIL']}
        for y in range(h):          # navy skirt edges -> black, except the whale tail's own shading
            for x in range(w):
                if px[x, y][3] and px[x, y][:3] == rgb(0x33397a) and not any(
                        0 <= x + dx < w and 0 <= y + dy < h and px[x + dx, y + dy][3]
                        and px[x + dx, y + dy][:3] in tail for dx in (-1, 0, 1) for dy in (-1, 0, 1)):
                    px[x, y] = rgb(PX_SKIRT) + (255,)
    return im


def legs(im):
    """bottom row = black mary-janes, row above = white stockings (as build_skin.legs)"""
    px = im.load()
    w, h = im.size
    op = bs.opaque_map(im)
    rows = [y for y in range(h) if any(op[y])]
    if not rows:
        return
    bottom = rows[-1]
    skirt, dark, skin = rgb(SKIRT), rgb(DARK), rgb(SKIN_SH)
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


# her own anims that are effects or poses without a standing body
NO_TAIL = bs.NO_TAIL + ('spawn', 'orb', 'boost')
NO_SHOES = bs.NO_SHOES + ('spawn', 'orb', 'boost', 'laugh')


# Proxy-chan (中转酱): the same girl as DeepSeek-chan, recoloured into Claude-chan's colours.
# Everything blue that gives her away stays blue: eyes, tail, inner locks (30428f), hair tips
# (8fb4ff). Only the outer hair turns orange (Claude-chan's sprite colours, build_theo_sprites.py).
PX_ORANGE, PX_ORANGE_SH, PX_ORANGE_DK = 0xe47e36, 0xbd6335, 0xa7472d
PX_DRESS, PX_SKIRT, PX_DARK = 0x2e2428, 0x231b20, 0x171114
PX_BOW, PX_SUN = 0x171114, 0xf2b335         # black bow tie, sunflower yellow
PX_EYE = 0x3e6ee0                           # DeepSeek-chan's blue eyes, a step brighter
PROXY = dict(
    DRESS=PX_DRESS, SKIRT=PX_SKIRT, DARK=PX_DARK,
    SKIN=0xeec39a, SKIN_SH=0xd9a066,
    PALETTE={            # vanilla Badeline colour -> Proxy-chan (frames the redraw does not cover)
        0x47365d: 0xf6f7ff, 0x2f263e: PX_DRESS, 0x7d3030: PX_DRESS, 0x23152e: PX_SKIRT,
        0x45283c: PX_DARK, 0x702c1c: PX_DRESS,
        0xe4e2e1: 0xeec39a, 0x858382: 0xd9a066,
        0x672141: PX_ORANGE, 0x3e1139: PX_ORANGE_DK,
        0x677788: 0xf6f7ff, 0x42505f: 0x8fb4ff,
        0xe44444: PX_EYE,
    },
    REDRAW={             # DeepSeek-chan redraw colour -> Proxy-chan
        0x34509f: PX_ORANGE,      # navy hair -> orange
        0x243272: 0x243272,       # tail fluke stays blue
        0x2a2a54: PX_SKIRT,       # navy dress -> black
        0x2a2f63: PX_DRESS,
        0x3a3d66: 0x4a3a3e,
        0x1c1f45: PX_DARK,        # dark navy (shoes, shading) -> black; eyes are found before this
    },
    EYE=PX_EYE,
    TAIL=(0x30428f, 0x8fb4ff, 0x243272),          # DeepSeek-chan's blue whale tail
    HAIR_CONFIG="""# Proxy-chan: Claude-chan's orange hair, but DeepSeek-chan's blue shows at the tips.
# bangs textures are DeepSeek-chan's 14x13 ones (whale fins + ahoge); vanilla bangs sit at (2,3)
BangsOrigin: 7, 8
HairAttrWithDashes:
""" + ''.join(f"""- Dashes: {d}
  Color: "E47E36"
  Length: 6
  Scale: 1, 0.4
  SegmentAttrs:
  - Segment: -1
    Color: "5E86E2"
  - Segment: -2
    Color: "D97A35"
""" for d in range(3)),
    NAME='Proxy-chan',
)
HARNESS = dict(DRESS=DRESS, SKIRT=SKIRT, DARK=DARK, SKIN=SKIN, SKIN_SH=SKIN_SH, PALETTE=PALETTE,
               REDRAW=REDRAW, EYE=0xe5373f, TAIL=(0x2e2633, 0x8a8494, 0x17121b),
               HAIR_CONFIG=HAIR_CONFIG, NAME='Harness-chan')
PROFILE = HARNESS


def use(profile):
    global DRESS, SKIRT, DARK, SKIN, SKIN_SH, PALETTE, REDRAW, EYE, HAIR_CONFIG, PROFILE
    PROFILE = profile
    DRESS, SKIRT, DARK = profile['DRESS'], profile['SKIRT'], profile['DARK']
    SKIN, SKIN_SH = profile['SKIN'], profile['SKIN_SH']
    PALETTE, REDRAW, HAIR_CONFIG = profile['PALETTE'], profile['REDRAW'], profile['HAIR_CONFIG']
    EYE = rgb(profile['EYE'])
    bs.TAIL, bs.TAIL_BELLY, bs.TAIL_FLUKE = (rgb(c) for c in profile['TAIL'])


def sunflowers(im):
    """Proxy-chan only: the neck bow becomes black with a sunflower brooch (its mid blue
    5a78d5 -> yellow, 33397a -> black) and the blue bow on the headdress a sunflower. The tail
    uses the same blues, so only pixels next to the face (bow) or the white headdress count."""
    px = im.load()
    w, h = im.size
    skin = {rgb(c) for c in REDRAW_SKIN + (0x916c70,)}     # + the dark tone of lying / tired faces
    face = [(x, y) for y in range(h) for x in range(w) if px[x, y][3] and px[x, y][:3] in skin]
    if not face:
        return
    fy0 = min(y for _, y in face)
    hy = [y for x, y in face if y < fy0 + 7]               # the head: top rows of skin
    fx0, fx1, fy1 = min(x for x, y in face if y in hy), max(x for x, y in face if y in hy), max(hy)
    for y in range(fy1 - 1, min(h, fy1 + 4)):
        for x in range(fx0 - 1, fx1 + 2):
            if 0 <= x < w and px[x, y][3]:
                c = px[x, y][:3]
                if c == rgb(0x5a78d5):
                    px[x, y] = rgb(PX_SUN) + (255,)
                elif c == rgb(0x33397a):
                    px[x, y] = rgb(PX_BOW) + (255,)
    white = rgb(0xf6f7ff)
    for y in range(0, fy0):
        for x in range(w):
            if px[x, y][3] and px[x, y][:3] == rgb(0x8fb4ff) and any(
                    0 <= x + dx < w and 0 <= y + dy < h and px[x + dx, y + dy][:3] == white
                    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1))):
                px[x, y] = rgb(PX_SUN) + (255,)


def main():
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    who = next((a.split('=', 1)[1] for a in sys.argv[1:] if a.startswith('--badeline=')), 'px')
    use({'hc': HARNESS, 'px': PROXY}[who])
    van, sprites_xml, mod = args[:3]
    built = args[3] if len(args) > 3 else None
    meta = hair_meta(sprites_xml, 'badeline')
    out = os.path.join(mod, 'Graphics', 'Atlases', 'Gameplay', 'DeepSeekChan', 'badeline')
    with frame_output(out) as stage:
        generate(stage, van, sprites_xml, mod, built, meta)


def generate(out, van, sprites_xml, mod, built, meta):
    redrawn = 0
    n = 0
    for f in image_files(os.path.join(van, 'badeline')):
        a, i = bs.split_name(f)
        im = Image.open(os.path.join(van, 'badeline', f)).convert('RGBA')
        src = built and next((p for p in (os.path.join(built, 'badeline', f), os.path.join(built, 'player', f))
                              if os.path.exists(p)), None)
        if src and im.size == (32, 32):
            recolor_redraw(Image.open(src).convert('RGBA')).save(os.path.join(out, f))
            n += 1
            redrawn += 1
            continue
        if a != 'orb':     # the boss orb is an attack: out of scope, keep vanilla
            recolor(im)
            if im.size == (32, 32):
                if a not in NO_SHOES:
                    legs(im)
                if a not in NO_TAIL:
                    bs.add_tail(im, i)
                hm = meta.get(a)
                if hm and i < len(hm):
                    bs.add_headdress(im, hm[i])
        im.save(os.path.join(out, f))
        n += 1
    if not n:
        raise ValueError('no Badeline frames')
    # bangs + hair texture: DeepSeek-chan's (same face, same fins), tinted by HairConfig
    src = os.path.join(mod, 'Graphics', 'Atlases', 'Gameplay', 'DeepSeekChan', 'player')
    for f in ('bangs00.png', 'bangs01.png', 'bangs02.png', 'hair00.png'):
        shutil.copy(os.path.join(src, f), os.path.join(out, f))
    os.makedirs(os.path.join(out, 'skinConfig'))
    open(os.path.join(out, 'skinConfig', 'HairConfig.yaml'), 'w').write(HAIR_CONFIG)
    # Sprites.xml: the vanilla block with only the texture folder changed
    src_xml = open(sprites_xml, encoding='utf-8-sig').read()
    block = re.search(r'  <badeline path="characters/badeline/">.*?</badeline>', src_xml, re.S).group(0)
    block = block.replace('path="characters/badeline/"', 'path="DeepSeekChan/badeline/"', 1)
    xml = ('<?xml version="1.0" encoding="utf-8" ?>\n<Sprites>\n'
           f'  <!-- Badeline -> {PROFILE["NAME"]}: vanilla block, only path= changed (tools/build_badeline_sprites.py) -->\n'
           + block + '\n')
    # her Chapter 6 boss, once tools/build_boss_sprites.py has written its frames
    if os.path.isdir(os.path.join(mod, 'Graphics', 'Atlases', 'Gameplay', 'DeepSeekChan', 'badelineBoss')):
        boss = re.search(r'  <badeline_boss path="characters/badelineBoss/".*?</badeline_boss>', src_xml, re.S).group(0)
        boss = boss.replace('path="characters/badelineBoss/"', 'path="DeepSeekChan/badelineBoss/"', 1)
        xml += ('\n  <!-- Badeline boss (Ch.6) -> Proxy-chan: vanilla block, only path= changed'
                ' (frames: tools/build_boss_sprites.py) -->\n' + boss + '\n')
    xml += '</Sprites>\n'
    open(os.path.join(mod, 'Graphics', 'DeepSeekChan', 'xml', 'Sprites.xml'), 'w').write(xml)
    print(PROFILE['NAME'], 'badeline frames:', n, f'({redrawn} from the redraw)')


if __name__ == '__main__':
    main()
