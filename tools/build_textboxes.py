"""Recolour the vanilla dialogue textbox frames for the skins.

    python tools/build_textboxes.py vanilla/portraits mod

The game looks up `textbox/<textbox attr>` in the Portraits atlas, plus
`<name>_ask` (choice prompt) and `<name>_mini` (mini textbox) when they exist.
So textbox="DeepSeekChan/madeline" reads
mod/Graphics/Atlases/Portraits/textbox/DeepSeekChan/madeline.png.

Only colours change: lightness and alpha are kept, so the shape, texture and
text contrast stay exactly as in vanilla.
"""
import sys
from pathlib import Path

import numpy as np
from PIL import Image


def rgb_to_hsv(rgb):
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    mx, mn = rgb.max(-1), rgb.min(-1)
    d = mx - mn
    h = np.zeros_like(mx)
    m = d > 0
    rm = m & (mx == r)
    gm = m & (mx == g) & ~rm
    bm = m & ~rm & ~gm
    h[rm] = ((g - b)[rm] / d[rm]) % 6
    h[gm] = (b - r)[gm] / d[gm] + 2
    h[bm] = (r - g)[bm] / d[bm] + 4
    h = h * 60.0
    s = np.where(mx > 0, d / np.maximum(mx, 1e-9), 0)
    return h, s, mx


def hsv_to_rgb(h, s, v):
    h = (h % 360) / 60.0
    i = np.floor(h).astype(int) % 6
    f = h - np.floor(h)
    p, q, t = v * (1 - s), v * (1 - s * f), v * (1 - s * (1 - f))
    out = np.zeros(h.shape + (3,))
    for k, (a, b, c) in enumerate([(v, t, p), (q, v, p), (p, v, t),
                                   (p, q, v), (t, p, v), (v, p, q)]):
        sel = i == k
        out[sel] = np.stack([a[sel], b[sel], c[sel]], -1)
    return out


def hue_in(h, lo, hi):
    return (h >= lo) & (h < hi) if lo < hi else (h >= lo) | (h < hi)


def deepseek(rgb, h, s, v):
    """Madeline's dark plum panel and mauve ornaments -> DeepSeek navy/blue."""
    s2 = np.clip(s * 1.6 + 0.10, 0, 0.85)
    v2 = np.clip(v * 1.10, 0, 1)
    return np.full_like(h, 226.0), s2, v2


def claude(rgb, h, s, v):
    """Theo's teal plaid with green stripes and orange stitches ->
    warm brown plaid with terracotta stripes and Claude-orange stitches."""
    green = hue_in(h, 80, 200) & (s > 0.15)
    stitch = hue_in(h, 10, 50) & (s > 0.4) & (v > 0.25)
    h2 = np.full_like(h, 22.0)
    s2 = np.clip(s * 0.9 + 0.25, 0, 0.6)
    v2 = v.copy()
    # stripes: terracotta, a touch brighter so the plaid still reads
    h2[green] = 14.0
    s2[green] = np.clip(s[green] + 0.25, 0, 0.7)
    v2[green] = np.clip(v[green] * 1.4, 0, 1)
    # stitching: Claude orange (#D97757 ~ h15 s0.6 v0.85)
    h2[stitch] = 15.0
    s2[stitch] = 0.62
    v2[stitch] = np.clip(v[stitch] * 1.3, 0, 0.92)
    return h2, s2, v2


def harness(rgb, h, s, v):
    """Badeline's dark violet panel -> Harness-chan black-red (crimson hue, a bit more saturated)."""
    return np.full_like(h, 350.0), np.clip(s * 1.3, 0, 0.85), v


def proxy(rgb, h, s, v):
    """Badeline's dark violet panel -> Proxy-chan: Claude-chan's warm brown-orange (her disguise)."""
    return np.full_like(h, 20.0), np.clip(s * 1.3 + 0.05, 0, 0.8), v


def gpt(rgb, h, s, v):
    """Granny's red-brown box -> GPT-chan: dark pearl-lavender panel, pale gold trim."""
    h2 = np.full_like(h, 255.0)
    s2 = np.clip(s * 0.5, 0, 0.35)
    trim = v > 0.45
    h2[trim] = 45.0
    s2[trim] = np.clip(s[trim] * 0.8 + 0.15, 0, 0.6)
    return h2, s2, v


def gemini(rgb, h, s, v):
    """Oshiro's boxes -> Gemini-chan blue-violet."""
    return np.full_like(h, 262.0), np.clip(s * 1.2 + 0.05, 0, 0.85), v


# Badeline's box follows the candidate built by build_portraits.py --badeline=
BADELINE_BOX = {"hc": harness, "px": proxy}

JOBS = [
    # (vanilla name, output name, recolour)
    ("madeline", "DeepSeekChan/madeline", deepseek),
    ("madeline_ask", "DeepSeekChan/madeline_ask", deepseek),
    ("theo", "ClaudeChan/theo", claude),
    ("theo_ask", "ClaudeChan/theo_ask", claude),
    ("theo_mini", "ClaudeChan/theo_mini", claude),
    # v1.6 cast (general skins GPTChanGranny, GeminiChanOshiro)
    ("granny", "GPTChan/granny", gpt),
    ("oshiro", "GeminiChan/oshiro", gemini),
    ("oshiro_overlay", "GeminiChan/oshiro_overlay", gemini),
    # Badeline candidate (--badeline=hc|px, default hc)
    ("badeline", "DeepSeekChan/badeline", "badeline"),
    ("badeline_mini", "DeepSeekChan/badeline_mini", "badeline"),
]


def recolour(img, fn):
    a = np.asarray(img.convert("RGBA")).astype(float) / 255.0
    rgb, alpha = a[..., :3], a[..., 3:]
    h, s, v = rgb_to_hsv(rgb)
    out = hsv_to_rgb(*fn(rgb, h, s, v))
    return Image.fromarray((np.concatenate([out, alpha], -1) * 255 + 0.5).astype(np.uint8))


def main(vanilla_portraits, mod_dir, pick="hc"):
    src = Path(vanilla_portraits) / "textbox"
    dst = Path(mod_dir) / "Graphics/Atlases/Portraits/textbox"
    for name, out, fn in JOBS:
        fn = BADELINE_BOX[pick] if fn == "badeline" else fn
        img = Image.open(src / f"{name}.png")
        path = dst / f"{out}.png"
        path.parent.mkdir(parents=True, exist_ok=True)
        recolour(img, fn).save(path)
        print("wrote", path)


if __name__ == "__main__":
    pick = next((a.split("=", 1)[1] for a in sys.argv[1:] if a.startswith("--badeline=")), "hc")
    main(*[a for a in sys.argv[1:] if not a.startswith("--")][:2], pick)
