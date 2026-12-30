"""Build the Nano Banana jobs for the Farewell ending frames (tools/story_data.FAREWELL_*).

usage: make_farewell_kit.py lock|rest [<job dir>]     default ~/Downloads/nano-banana-farewell-<mode>
    lock  07, 00, 14, 18 from the vanilla frame: 1_vanilla, 2_ds_master
    rest  every other frame: 1_vanilla (for a patch: its base frame with the patch on it),
          2_our_lock (portrait_kit/farewell/<lock>.png, the approved lock result), 3_vanilla_lock
Frames are cropped to their box (the opaque rectangle in the 1920x1080 frame).
"""
import os, shutil, sys
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit_output import kit_output  # noqa: E402
from story_data import FAREWELL_LOCK, FAREWELL_REST  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
VAN = os.path.join(ROOT, 'vanilla', 'story', 'Farewell')
OURS = os.path.join(ROOT, 'portrait_kit', 'farewell')
NOTE = {'01': 'Image 1 shows the frame with her eyes squeezed shut and crying harder.',
        '15': 'Only her face in bed changes (eyes as in image 1).',
        '16': 'Only her face in bed changes (eyes as in image 1).',
        '17': 'Only her face in bed changes (eyes as in image 1).',
        '19': 'Only her face at the desk changes, as in image 1.',
        '20': 'Only her face at the desk changes, as in image 1.'}


def frame(n):
    return Image.open(os.path.join(VAN, n + '.png')).convert('RGBA')


def crop(im):
    return im.crop(im.getbbox()).convert('RGB')


def prompts():
    t = open(os.path.join(ROOT, 'docs', 'story_kit', 'farewell_prompt.txt'), encoding='utf-8').read()
    lock, rest = t.split('=== REST')
    return lock.split('=== LOCK', 1)[1].strip(), rest.strip()


def main():
    mode = sys.argv[1]
    job = sys.argv[2] if len(sys.argv) > 2 else os.path.expanduser(f'~/Downloads/nano-banana-farewell-{mode}')
    P_LOCK, P_REST = prompts()
    with kit_output(job) as stage:
        generate(stage, job, mode, P_LOCK, P_REST)


def generate(stage, job, mode, P_LOCK, P_REST):
    if mode == 'lock':
        for n, what in FAREWELL_LOCK.items():
            d = os.path.join(stage, f'fw_{n}'); os.makedirs(d)
            crop(frame(n)).save(os.path.join(d, '1_vanilla.png'))
            shutil.copy(os.path.join(ROOT, 'portrait_kit', 'generated', 'ds_master.png'), os.path.join(d, '2_ds_master.png'))
            open(os.path.join(d, 'prompt.txt'), 'w', encoding='utf-8').write(P_LOCK.replace('{WHAT}', what) + '\n')
    else:
        for n, (lock, base) in FAREWELL_REST.items():
            d = os.path.join(stage, f'fw_{n}'); os.makedirs(d)
            if base:
                b = frame(base); b.alpha_composite(frame(n)); crop_box = frame(base).getbbox()
                b.crop(crop_box).convert('RGB').save(os.path.join(d, '1_vanilla.png'))
            else:
                crop(frame(n)).save(os.path.join(d, '1_vanilla.png'))
            src = os.path.join(OURS, lock + '.png')
            if not os.path.exists(src):
                raise SystemExit(f'missing {src}: approve the lock job first')
            shutil.copy(src, os.path.join(d, '2_our_lock.png'))
            crop(frame(lock)).save(os.path.join(d, '3_vanilla_lock.png'))
            open(os.path.join(d, 'prompt.txt'), 'w', encoding='utf-8').write(
                P_REST.replace('{NOTE}', NOTE.get(n, '')).replace(' \n', '\n') + '\n')
    print(len(os.listdir(stage)), 'sheets ->', job)


if __name__ == '__main__':
    main()
