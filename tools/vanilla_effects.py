"""Effect pixels that a Nano Banana sheet cannot carry, put back from the vanilla frame.

The sheet samplers read white as the grid background, so a white flash, spark or shape around a
character comes back transparent. These helpers restore them; the sprite builders call them:

  dream_symbol()    build_player_sprites.py, build_player_modes.py: the shapes the player turns into
                    inside a dream block (dreamDash02-18) are effects, not a pose
  restore_white()   build_npc_sprites.py: white flashes and sparks beside the body
                    (Oshiro's charge warning boss27-29, the stars of boss68-71, ...)
  drop_orphans()    build_player_sprites.py: 1-2 px left over where the game hair was cut out
"""
import numpy as np
from PIL import Image

DREAM_SYMBOLS = {f'dreamDash{i:02d}' for i in range(2, 19)}
# vanilla colour (player / player_badeline / badeline) -> DeepSeek-chan's palette (build_player_sprites.SEED)
DREAM_COLOURS = {0xffffff: 0xf6f7ff, 0xfff4e7: 0xf6f7ff, 0x5fcde4: 0x8fb4ff, 0xe44444: 0x8fb4ff,
                 0x3f3f74: 0x3a3d66, 0x2f263e: 0x3a3d66, 0x7d3030: 0x3a3d66, 0x040000: 0x000000}
WHITE = 235         # every channel at least this


def load(path):
    return np.array(Image.open(path).convert('RGBA'))


def components(mask):
    """8-connected groups of True pixels, each a list of (y, x), largest first."""
    left, out = mask.copy(), []
    h, w = mask.shape
    for y, x in zip(*np.nonzero(mask)):
        if not left[y, x]:
            continue
        left[y, x] = False
        group, todo = [], [(y, x)]
        while todo:
            j, i = todo.pop()
            group.append((j, i))
            for b in range(max(j - 1, 0), min(j + 2, h)):
                for a in range(max(i - 1, 0), min(i + 2, w)):
                    if left[b, a]:
                        left[b, a] = False
                        todo.append((b, a))
        out.append(group)
    return sorted(out, key=len, reverse=True)


def dream_symbol(path):
    """The vanilla dream-block shape in DeepSeek-chan's colours (RGBA array)."""
    out = load(path)
    for y, x in zip(*np.nonzero(out[..., 3])):
        r, g, b = (int(c) for c in out[y, x, :3])
        k = DREAM_COLOURS[(r << 16) | (g << 8) | b]
        out[y, x, :3] = k >> 16, (k >> 8) & 255, k & 255
    return out


def is_white(v):
    return (v[..., 3] > 0) & (v[..., :3].min(-1) >= WHITE)


def restore_white(frame, vanilla):
    """-> (frame, pixels put back). Three cases, all measured on the vanilla frame:
    a disc behind a black silhouette: everything vanilla fills around the new body is white;
    a streak across the whole sprite: drawn on top, as in vanilla;
    loose white groups (sparks, stars): copied where the new body leaves room."""
    out, white = frame.copy(), is_white(vanilla)
    solid = vanilla[..., 3] > 0
    put = np.zeros_like(white)
    groups = components(solid)
    colours = {tuple(c) for c in vanilla[solid][:, :3]}
    if len(colours) == 2 and white.sum() > .6 * solid.sum() and white[solid.any(1).argmax()].any():
        put |= solid & (out[..., 3] == 0)
    width = np.ptp(np.nonzero(solid.any(0))[0]) + 1 if solid.any() else 0
    for y in range(white.shape[0]):
        if width >= 40 and white[y].sum() >= .95 * width:
            put[y] |= white[y]
    for g in groups[1:]:
        ys, xs = np.array(g).T
        if white[ys, xs].mean() >= .8:
            put[ys, xs] |= out[ys, xs, 3] == 0
    put &= ~((out[..., 3] > 0) & (out[..., :3].min(-1) >= WHITE))
    out[put] = 255
    return out, int(put.sum())


def drop_orphans(frame, vanilla, size=2):
    """Clear groups of at most `size` pixels, unless vanilla draws such specks in this frame too."""
    if any(len(g) <= size for g in components(vanilla[..., 3] > 0)):
        return frame
    out = frame.copy()
    for g in components(frame[..., 3] > 0)[1:]:
        if len(g) <= size:
            for y, x in g:
                out[y, x] = 0
    return out
