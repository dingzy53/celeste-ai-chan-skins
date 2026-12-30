"""Build the two player-mode sprites that need no new art: Proxy-chan as the player ("Otherself",
vanilla `player_badeline`) and DeepSeek-chan's replay ghost ("Silhouette", vanilla `player_playback`).

usage: build_player_modes.py <vanilla characters dir> <vanilla Sprites.xml> <mod root> <built dir>

Measured from the game files: `player_badeline` is Madeline's `player` poses in Badeline's palette
(479 of 543 frames have identical alpha masks, the rest differ by 1-5 px or are effects), and
`player_playback` is exactly `player_no_backpack` (238/238 masks) painted white with a black
outline. So:

- DeepSeekChan/player_badeline/: every frame DeepSeek-chan's redraw covers (<built>/player/,
  written by build_player_sprites.py) recoloured to Proxy-chan, the rest the vanilla
  player_badeline frame recoloured, exactly as build_badeline_sprites.py --badeline=px does
  for the `badeline` NPC. Her HairConfig (orange, blue last segment) and DeepSeek-chan's bangs.
  skinConfig/CharacterConfig.yaml sets BadelineMode: true (vanilla behaviour of that mode).
- DeepSeekChan/playback/: every frame of DeepSeek-chan's shipped `player` set, outline pixels black
  (#040000) and everything else white, like vanilla. CharacterConfig SilhouetteMode: true (what
  SMH+ assumes for vanilla's Playback mode). Bangs: DeepSeek-chan's, white.

SkinModHelperPlus picks these as player skins from its menu (Mod Options > Skin Mod Helper):
"Otherself variant" (shown with "Show Otherself variant" on) lists Player_List skins, "Silhouette
variant" lists Silhouette_List skins (SMH+ SkinModHelperUI.cs / PlayerSkinSystem.cs). The skin
entries are in mod/SkinModHelperConfig.yaml and the sprite ids in mod/Graphics/Sprites.xml.
"""
import os, shutil, sys
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from frame_output import frame_output  # noqa: E402
import build_skin as bs                  # noqa: E402
import build_badeline_sprites as bb      # noqa: E402
import vanilla_effects as fx             # noqa: E402

OUTLINE = {(0, 0, 0), (4, 0, 0)}
WHITE, BLACK = (255, 255, 255), (4, 0, 0)
EFFECTS = ('bubble', 'death_h', 'startStarFly', 'starMorph', 'starFly', 'grab')   # red there is an effect


def frames(folder):
    for dp, _, fs in os.walk(folder):
        for f in sorted(fs):
            if f.endswith('.png') and not f.startswith('.'):
                yield os.path.relpath(os.path.join(dp, f), folder)


def otherself(van, sprites_xml, gp, built):
    bb.use(bb.PROXY)
    meta = bs.load_hair_meta(sprites_xml)['player']
    out = os.path.join(gp, 'player_badeline')
    with frame_output(out) as stage:
        build_otherself(stage, van, gp, built, meta)


def build_otherself(out, van, gp, built, meta):
    n = redrawn = 0
    for rel in frames(os.path.join(van, 'player_badeline')):
        f = os.path.basename(rel)
        a, i = bs.split_name(f)
        os.makedirs(os.path.join(out, os.path.dirname(rel)), exist_ok=True)
        im = Image.open(os.path.join(van, 'player_badeline', rel)).convert('RGBA')
        src = os.path.join(built, 'player', f)
        if os.path.dirname(rel) == '' and os.path.exists(src) and im.size == (32, 32):
            # inside a dream block Badeline turns into shapes of her own (a bat for Madeline's bird)
            art = (Image.fromarray(fx.dream_symbol(os.path.join(van, 'player_badeline', rel))).copy()
                   if f[:-4] in fx.DREAM_SYMBOLS else Image.open(src).convert('RGBA'))
            bb.recolor_redraw(art).save(os.path.join(out, rel))
            n += 1
            redrawn += 1
            continue
        bb.recolor(im)
        if a not in EFFECTS:      # Badeline's glowing red eyes (ff0000) -> Proxy-chan's blue
            px = im.load()
            for y in range(im.height):
                for x in range(im.width):
                    if px[x, y][3] and px[x, y][:3] == (255, 0, 0):
                        px[x, y] = bb.EYE + (px[x, y][3],)
        if im.size == (32, 32) and os.path.dirname(rel) == '':
            if a not in bb.NO_SHOES:
                bb.legs(im)
            if a not in bb.NO_TAIL:
                bs.add_tail(im, i)
            hm = meta.get(a)
            if hm and i < len(hm):
                bs.add_headdress(im, hm[i])
        im.save(os.path.join(out, rel))
        n += 1
    if not n:
        raise ValueError('no Otherself frames')
    ds = os.path.join(gp, 'player')
    for f in ('bangs00.png', 'bangs01.png', 'bangs02.png', 'hair00.png'):
        shutil.copy(os.path.join(ds, f), os.path.join(out, f))
    os.makedirs(os.path.join(out, 'skinConfig'))
    open(os.path.join(out, 'skinConfig', 'HairConfig.yaml'), 'w').write(bb.HAIR_CONFIG)
    open(os.path.join(out, 'skinConfig', 'CharacterConfig.yaml'), 'w').write(
        '# Proxy-chan as the player ("Otherself"): behave like vanilla player_badeline\nBadelineMode: true\n')
    print('player_badeline:', n, f'frames ({redrawn} from the redraw)')


def ghost(van, gp):
    # every frame of DeepSeek-chan's `player` set (she has no backpack, so these are her no-backpack
    # poses): the ghost copies `player`, whose anims need them all (vanilla ships only 238)
    src = os.path.join(gp, 'player')
    out = os.path.join(gp, 'playback')
    with frame_output(out) as stage:
        build_ghost(stage, src)


def build_ghost(out, src):
    n = 0
    for rel in [r for r in frames(src) if not r.startswith('skinConfig')]:
        im = Image.open(os.path.join(src, rel)).convert('RGBA')
        px = im.load()
        for y in range(im.height):
            for x in range(im.width):
                r, g, b, a = px[x, y]
                if a:
                    px[x, y] = (BLACK if (r, g, b) in OUTLINE else WHITE) + (a,)
        os.makedirs(os.path.join(out, os.path.dirname(rel)), exist_ok=True)
        im.save(os.path.join(out, rel))
        n += 1
    os.makedirs(os.path.join(out, 'skinConfig'))
    shutil.copy(os.path.join(src, 'skinConfig', 'HairConfig.yaml'), os.path.join(out, 'skinConfig'))
    with open(os.path.join(out, 'skinConfig', 'CharacterConfig.yaml'), 'w') as f:
        f.write('# DeepSeek-chan replay ghost ("Silhouette"): behave like vanilla player_playback\nSilhouetteMode: true\n')
    print('player_playback:', n, 'frames')


def main_sprites_xml(sprites_xml, mod):
    """mod/Graphics/Sprites.xml. Everest resolves copy= one level only: copying player_no_backpack,
    player_badeline or player_playback (each `copy="player"` plus a few anims of its own) would give
    only those few anims ("missing animation: idle" from SMH+, an empty sprite in game). So every
    skin copies `player` and repeats the vanilla element's own children inline."""
    import re
    src = open(sprites_xml, encoding='utf-8-sig').read()

    def inner(tag):
        m = re.search(rf'  <{tag} copy="player" path="[^"]*"(/>|>(.*?)</{tag}>)', src, re.S)
        return (m.group(2) or '').strip('\n')

    def block(sid, tag, path):
        body = inner(tag) if tag != 'player' else ''
        if not body.strip():
            return f'  <{sid} copy="player" path="{path}" />\n'
        return f'  <{sid} copy="player" path="{path}">\n{body.rstrip()}\n  </{sid}>\n'
    xml = ('<?xml version="1.0" encoding="utf-8" ?>\n<Sprites>\n'
           '  <!-- Written by tools/build_player_modes.py. Every vanilla player animation (same frame counts,\n'
           '       delays and hair metadata); only the texture folder changes. Everest resolves copy= one level\n'
           '       only, so the skins based on player_no_backpack / player_badeline / player_playback copy\n'
           '       `player` and repeat that element\'s own anims here. -->\n'
           + block('DeepSeekChanMaid', 'player', 'DeepSeekChan/player/')
           + block('DeepSeekChanMaid_NB', 'player_no_backpack', 'DeepSeekChan/player_NB/')
           + '  <!-- Proxy-chan as the player (SMH+ "Otherself variant") -->\n'
           + block('ProxyChanOtherself', 'player_badeline', 'DeepSeekChan/player_badeline/')
           + '  <!-- DeepSeek-chan\'s replay ghost (SMH+ "Silhouette variant") -->\n'
           + block('DeepSeekChanGhost', 'player_playback', 'DeepSeekChan/playback/')
           + '</Sprites>\n')
    open(os.path.join(mod, 'Graphics', 'Sprites.xml'), 'w', encoding='utf-8').write(xml)


def main():
    van, sprites_xml, mod, built = sys.argv[1:5]
    gp = os.path.join(mod, 'Graphics', 'Atlases', 'Gameplay', 'DeepSeekChan')
    otherself(van, sprites_xml, gp, built)
    ghost(van, gp)
    main_sprites_xml(sprites_xml, mod)


if __name__ == '__main__':
    main()
