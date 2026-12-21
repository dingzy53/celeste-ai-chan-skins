"""Build the Nano Banana kit for Harness-chan's master portrait and normal sheet (Badeline's replacement).

usage: make_harness_kit.py <Celeste Content/Graphics/Atlases/Portraits> <design sheet> <out dir>

<design sheet> is the "07 black red maid" three-view (aigengtu AI 萌图 三视图设定集, via the
deepseek-whale-girl-gallery), kept in portrait_kit/harness/refs/ (gitignored).
Writes one folder per Gemini chat, attachments numbered in attach order, nothing else:
  step1_master/  1_harness_design_sheet.png  2_harness_face_closeup.png  3_style_ds_master.png
                 4_style_ds_normal_sheet.png  prompt.txt
  step2_normal/  2_style_ds_normal_sheet.png  3_guide_badeline_normal.png  prompt.txt
                 (image 1 is your approved master, saved as portrait_kit/generated/hc_master.png)
and, once hc_master.png and hc_normal.png exist, step 3 into the repo (committed, synced to
~/Downloads/nano-banana-harness-emotions/ with rsync):
  docs/harness_kit/step3_emotions/NN_<sheet>/  1_hc_master.png  2_hc_normal.png  3_guide.png  prompt.txt
Prompts come from docs/harness_kit/; the steps are in docs/harness-portrait-prompts.md.
"""
import os
import shutil
import sys

from PIL import Image

sys.path.insert(0, os.path.dirname(__file__))
from make_portrait_kit import guide  # noqa: E402
import badeline_emotion_kit  # noqa: E402

ROOT = os.path.join(os.path.dirname(__file__), '..')
PROMPTS = os.path.join(ROOT, 'docs', 'harness_kit')
DS_MASTER = os.path.join(ROOT, 'portrait_kit', 'generated', 'ds_master.png')
DS_NORMAL = os.path.join(ROOT, 'portrait_kit', 'sheets', 'ds_normal.png')
HC_MASTER = os.path.join(ROOT, 'portrait_kit', 'generated', 'hc_master.png')
HC_NORMAL = os.path.join(ROOT, 'portrait_kit', 'generated', 'hc_normal.png')
FACE = (0.04, 0.03, 0.29, 0.38)   # front view head + collar, as fractions of the sheet


def main():
    atlas, ref, out = sys.argv[1:]
    s1, s2 = os.path.join(out, 'step1_master'), os.path.join(out, 'step2_normal')
    for d in (s1, s2):
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d)
    im = Image.open(ref).convert('RGB')
    im.resize((im.width * 2, im.height * 2), Image.LANCZOS).save(os.path.join(s1, '1_harness_design_sheet.png'))
    W, H = im.size
    face = im.crop((round(FACE[0] * W), round(FACE[1] * H), round(FACE[2] * W), round(FACE[3] * H)))
    k = 1024 / max(face.size)
    face.resize((round(face.width * k), round(face.height * k)), Image.LANCZOS).save(
        os.path.join(s1, '2_harness_face_closeup.png'))
    shutil.copy(DS_MASTER, os.path.join(s1, '3_style_ds_master.png'))
    shutil.copy(DS_NORMAL, os.path.join(s1, '4_style_ds_normal_sheet.png'))
    shutil.copy(os.path.join(PROMPTS, 'step1_master.txt'), os.path.join(s1, 'prompt.txt'))
    shutil.copy(DS_NORMAL, os.path.join(s2, '2_style_ds_normal_sheet.png'))
    # Badeline's vanilla "normal" frames 0,1,2,4,5,6: base, half blink, closed, ah, oh, ee
    guide(atlas, 'ghost', 'normal', [0, 1, 2, 4, 5, 6]).save(os.path.join(s2, '3_guide_badeline_normal.png'))
    shutil.copy(os.path.join(PROMPTS, 'step2_normal.txt'), os.path.join(s2, 'prompt.txt'))
    if os.path.exists(HC_MASTER) and os.path.exists(HC_NORMAL):
        badeline_emotion_kit.write(atlas, os.path.join(PROMPTS, 'step3_emotions.txt'), 'hc', HC_MASTER, HC_NORMAL,
                                   os.path.join(PROMPTS, 'step3_emotions'))
    print('kit written to', out)


if __name__ == '__main__':
    main()
