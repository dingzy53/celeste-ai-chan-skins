"""Build the Nano Banana kit for Proxy-chan's master portrait and normal sheet (a Badeline candidate).

usage: make_proxy_kit.py <Celeste Content/Graphics/Atlases/Portraits> <out dir>

Proxy-chan (中转酱) is DeepSeek-chan disguised as Claude-chan: the bilibili meme of API relay
stations (中转站) selling DeepSeek as Claude. Orange hair and Claude-chan's sunflower, but her blue
eyes, blue whale fins and blue under-hair give her away. Research and sources:
docs/proxy-portrait-prompts.md. The references are kept in portrait_kit/proxy/refs/ (gitignored):
  gangban_disguise_a.png, gangban_disguise_b.png   HLgangban/gangban-artworks comics (archived by
                                                   the DeepSeek Chan fan-art archive)
  yichen_fullbody.png                              frame of bilibili BV1LBnb6aERV (以尘动画)
Writes one folder per Gemini chat, attachments numbered in attach order, nothing else:
  step1_master/  1_proxy_design_board.png  2_claude_master.png  3_style_ds_master.png
                 4_style_ds_normal_sheet.png  prompt.txt
  step2_normal/  2_style_ds_normal_sheet.png  3_guide_badeline_normal.png  prompt.txt
                 (image 1 is your approved master, saved as portrait_kit/generated/px_master.png)
and, once px_master.png and px_normal.png exist, step 3 into the repo:
  docs/proxy_kit/step3_emotions/NN_<sheet>/  1_px_master.png  2_px_normal.png  3_guide.png  prompt.txt
"""
import os
import shutil
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
from kit_output import kit_output  # noqa: E402
from make_portrait_kit import guide  # noqa: E402
import badeline_emotion_kit  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), '..')
PROMPTS = os.path.join(ROOT, 'docs', 'proxy_kit')
REFS = os.path.join(ROOT, 'portrait_kit', 'proxy', 'refs')
DS_MASTER = os.path.join(ROOT, 'portrait_kit', 'generated', 'ds_master.png')
DS_NORMAL = os.path.join(ROOT, 'portrait_kit', 'sheets', 'ds_normal.png')
CL_MASTER = os.path.join(ROOT, 'portrait_kit', 'sheets', 'cl_master.png')
PX_MASTER = os.path.join(ROOT, 'portrait_kit', 'generated', 'px_master.png')
PX_NORMAL = os.path.join(ROOT, 'portrait_kit', 'generated', 'px_normal.png')
PANELS = (0, 392, 941, 1196)   # comic panels 2-3 (she is in disguise; panel 1 is before, 4 the ban)


def board():
    """gangban panels 2-3 (two versions) + the 以尘动画 full-body frame, side by side on white."""
    parts = [Image.open(os.path.join(REFS, f)).convert('RGB').crop(PANELS)
             for f in ('gangban_disguise_a.png', 'gangban_disguise_b.png')]
    h = parts[0].height
    full = Image.open(os.path.join(REFS, 'yichen_fullbody.png')).convert('RGB')
    parts.append(full.resize((round(full.width * h / full.height), h), Image.LANCZOS))
    out = Image.new('RGB', (sum(p.width for p in parts) + 20 * (len(parts) - 1), h), 'white')
    x = 0
    for p in parts:
        out.paste(p, (x, 0))
        x += p.width + 20
    return out


def main():
    atlas, out = sys.argv[1:]
    s1, s2 = os.path.join(out, 'step1_master'), os.path.join(out, 'step2_normal')
    with kit_output(s1) as first, kit_output(s2) as second:
        generate(atlas, first, second)
    print('kit written to', out)


def generate(atlas, s1, s2):
    board().save(os.path.join(s1, '1_proxy_design_board.png'))
    shutil.copy(CL_MASTER, os.path.join(s1, '2_claude_master.png'))
    shutil.copy(DS_MASTER, os.path.join(s1, '3_style_ds_master.png'))
    shutil.copy(DS_NORMAL, os.path.join(s1, '4_style_ds_normal_sheet.png'))
    shutil.copy(os.path.join(PROMPTS, 'step1_master.txt'), os.path.join(s1, 'prompt.txt'))
    shutil.copy(DS_NORMAL, os.path.join(s2, '2_style_ds_normal_sheet.png'))
    # Badeline's vanilla "normal" frames 0,1,2,4,5,6: base, half blink, closed, ah, oh, ee
    guide(atlas, 'ghost', 'normal', [0, 1, 2, 4, 5, 6]).save(os.path.join(s2, '3_guide_badeline_normal.png'))
    shutil.copy(os.path.join(PROMPTS, 'step2_normal.txt'), os.path.join(s2, 'prompt.txt'))
    if os.path.exists(PX_MASTER) and os.path.exists(PX_NORMAL):
        badeline_emotion_kit.write(atlas, os.path.join(PROMPTS, 'step3_emotions.txt'), 'px', PX_MASTER, PX_NORMAL,
                                   os.path.join(PROMPTS, 'step3_emotions'))


if __name__ == '__main__':
    main()
