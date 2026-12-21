"""Make Nano Banana clean-up sheets for the most-seen Claude-chan animations.

usage: make_cleanup_sheets.py <built ClaudeChan/theo dir> <anim kit dir> <out dir>

Each clean-up sheet has exactly the layout of the matching anim/sheet_NN.png (same cells,
labels, order), but shows our current built frames instead of Theo's. Nano Banana tidies the
face, eyes and flower; save the result as anim/results/clean_NN.jpg and
build_theo_sprites.py uses it in place of result_NN.jpg.
"""
import json
import os
import sys

from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, os.path.dirname(__file__))
from make_sprite_sheets import COLS, LH, Z, cell  # noqa: E402
from celeste_data import font as load_font  # noqa: E402

KEY_SHEETS = {1: 'idle', 3: 'think', 5: 'walk', 12: 'selfie'}


def main():
    built, kit, out = sys.argv[1:]
    os.makedirs(out, exist_ok=True)
    plan = json.load(open(os.path.join(kit, 'plan.json')))
    font = load_font(22)
    W = 32 * Z
    for n, label in KEY_SHEETS.items():
        ch = plan['sheets'][n - 1]
        rows = (len(ch['frames']) + COLS - 1) // COLS
        sheet = Image.new('RGB', (COLS * (W + 16) + 16, rows * (W + LH + 16) + 60), (255, 255, 255))
        d = ImageDraw.Draw(sheet)
        d.text((16, 16), f"Sheet {n}: {label} (clean-up). 32x32 frames at 8x, in animation order.",
               fill=(0, 0, 0), font=font)
        for k, name in enumerate(ch['frames']):
            r, c = divmod(k, COLS)
            x, y = 16 + c * (W + 16), 60 + r * (W + LH + 16)
            d.text((x, y), f'{k + 1}. {name}', fill=(0, 0, 0), font=font)
            sheet.paste(cell(Image.open(os.path.join(built, name + '.png')), font, name), (x, y + LH))
        sheet.save(os.path.join(out, f'clean_{n:02d}.png'))
        print(f'clean_{n:02d}.png', label, len(ch['frames']), 'frames')


if __name__ == '__main__':
    main()
