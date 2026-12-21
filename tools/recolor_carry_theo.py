"""Recolour Theo as Claude-chan in the player's carry-Theo frames (end of Chapter 5).

    python tools/recolor_carry_theo.py vanilla/characters/player mod

build_skin.py converts these frames like every other player frame, so Theo,
riding on DeepSeek-chan's back, comes out in DeepSeek blue. Theo and Madeline
share several colours, so each pixel is first given to one of them: seeds are
the colours only one of them uses, and a breadth-first fill spreads each seed
through the shared colours. Theo's pixels then get Claude-chan's palette
(the same map as the Chapter 5 crystal); Madeline's stay as build_skin made them.
"""
import os
import sys
from collections import deque

import numpy as np
from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
from build_theo_sprites import CRYSTAL  # noqa: E402

THEO_ONLY = {'2a140e', '331e16', 'df7126', '37946e', '306082'}
MAD_ONLY = {'d9a066', 'eec39a', '5b6ee1', 'ac3232', '5a1a1a'}
NEUTRAL = {'000000', '040000'}  # outlines: keep as they are
FRAMES = [f'walk_carry_theo{i:02d}' for i in range(19)] + ['carrytheo_collapse00']
SKINS = ['DeepSeekChan/player', 'DeepSeekChan/player_NB']


def hexes(a):
    return np.array([['%02x%02x%02x' % tuple(p[:3]) for p in row] for row in a])


def theo_mask(van):
    h, w = van.shape[:2]
    hx = hexes(van)
    on = (van[..., 3] > 0) & ~np.isin(hx, list(NEUTRAL))
    owner = np.zeros((h, w), int)  # 0 unknown, 1 Theo, 2 Madeline
    q = deque()
    for y in range(h):
        for x in range(w):
            if on[y, x] and hx[y, x] in THEO_ONLY | MAD_ONLY:
                owner[y, x] = 1 if hx[y, x] in THEO_ONLY else 2
                q.append((y, x))
    while q:
        y, x = q.popleft()
        for dy, dx in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            ny, nx = y + dy, x + dx
            if 0 <= ny < h and 0 <= nx < w and on[ny, nx] and not owner[ny, nx]:
                owner[ny, nx] = owner[y, x]
                q.append((ny, nx))
    return owner == 1, hx


def main(van_dir, mod):
    rgb = lambda h: [int(h[i:i + 2], 16) for i in (0, 2, 4)]
    for name in FRAMES:
        van = np.array(Image.open(os.path.join(van_dir, name + '.png')).convert('RGBA'))
        theo, hx = theo_mask(van)
        for skin in SKINS:
            path = os.path.join(mod, 'Graphics/Atlases/Gameplay', skin, name + '.png')
            if not os.path.exists(path):
                continue
            out = np.array(Image.open(path).convert('RGBA'))
            for old, new in CRYSTAL.items():
                out[theo & (hx == old), :3] = rgb(new)
            Image.fromarray(out, 'RGBA').save(path)
        print(name, int(theo.sum()), 'Theo pixels')


if __name__ == '__main__':
    main(*sys.argv[1:3])
