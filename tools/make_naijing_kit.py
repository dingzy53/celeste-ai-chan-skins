"""Build the Nano Banana kit for 奶鲸's master portrait and normal sheet (Badeline's replacement).

usage: make_naijing_kit.py <Celeste Content/Graphics/Atlases/Portraits> <奶鲸 reference image> <out dir>

Writes one folder per Gemini chat, attachments numbered in attach order:
  step1_master/  1_naijing_reference.png  2_style_ds_master.png  3_style_ds_normal_sheet.png  prompt.txt
  step2_normal/  2_style_ds_normal_sheet.png  3_guide_badeline_normal.png  prompt.txt
                 (image 1 is your approved master, saved as portrait_kit/generated/nj_master.png)
and, once nj_master.png and nj_normal.png exist, step 3 into the repo (committed, synced to
~/Downloads/nano-banana-naijing-emotions/ with rsync):
  docs/naijing_kit/step3_emotions/NN_<sheet>/  1_nj_master.png  2_nj_normal.png  3_guide.png  prompt.txt
                 (prompts from docs/naijing_kit/step3_emotions.txt)
Only images and prompts go in the kit; the steps are in docs/naijing-portrait-prompts.md.
Prompts come from docs/naijing_kit/. The style references are our own DeepSeek-chan portraits from
portrait_kit/ (gitignored), so the kit is built locally and never committed.
"""
import os
import shutil
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
from make_portrait_kit import guide  # noqa: E402
import badeline_emotion_kit  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), '..')
PROMPTS = os.path.join(ROOT, 'docs', 'naijing_kit')
DS_MASTER = os.path.join(ROOT, 'portrait_kit', 'generated', 'ds_master.png')
DS_NORMAL = os.path.join(ROOT, 'portrait_kit', 'sheets', 'ds_normal.png')
NJ_MASTER = os.path.join(ROOT, 'portrait_kit', 'generated', 'nj_master.png')
NJ_NORMAL = os.path.join(ROOT, 'portrait_kit', 'generated', 'nj_normal.png')

def main():
    atlas, ref, out = sys.argv[1:]
    s1, s2 = os.path.join(out, 'step1_master'), os.path.join(out, 'step2_normal')
    os.makedirs(s1, exist_ok=True)
    os.makedirs(s2, exist_ok=True)
    im = Image.open(ref).convert('RGB')
    scale = max(1, 1024 // max(im.size))
    im.resize((im.width * scale, im.height * scale), Image.LANCZOS).save(os.path.join(s1, '1_naijing_reference.png'))
    shutil.copy(DS_MASTER, os.path.join(s1, '2_style_ds_master.png'))
    shutil.copy(DS_NORMAL, os.path.join(s1, '3_style_ds_normal_sheet.png'))
    shutil.copy(os.path.join(PROMPTS, 'step1_master.txt'), os.path.join(s1, 'prompt.txt'))
    shutil.copy(DS_NORMAL, os.path.join(s2, '2_style_ds_normal_sheet.png'))
    # Badeline's vanilla "normal" frames 0,1,2,4,5,6: base, half blink, closed, ah, oh, ee
    guide(atlas, 'ghost', 'normal', [0, 1, 2, 4, 5, 6]).save(os.path.join(s2, '3_guide_badeline_normal.png'))
    shutil.copy(os.path.join(PROMPTS, 'step2_normal.txt'), os.path.join(s2, 'prompt.txt'))
    if os.path.exists(NJ_MASTER) and os.path.exists(NJ_NORMAL):
        badeline_emotion_kit.write(atlas, os.path.join(PROMPTS, 'step3_emotions.txt'), 'nj', NJ_MASTER, NJ_NORMAL,
                                   os.path.join(PROMPTS, 'step3_emotions'))
    print('kit written to', out)


if __name__ == '__main__':
    main()
