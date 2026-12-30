"""Build the Nano Banana jobs for the selfie photos (docs/selfie_kit/prompts.txt).

usage: make_selfie_kit.py [photos|filter] [<job dir>]
    photos  (default) selfie, selfieCampfire, selfieGondola -> ~/Downloads/nano-banana-selfie
    filter  selfieFilter, from our approved selfie (portrait_kit/selfie/selfie.png)
            -> ~/Downloads/nano-banana-selfie-filter

photos attachments: 1_vanilla (the photo), 2_ds_turnaround, 3_hc_turnaround (story_data.TURNAROUNDS).
filter attachments: 1_vanilla_selfie, 2_vanilla_filter, 3_our_selfie.
Vanilla images come from vanilla/story/selfie (tools/fetch_vanilla.sh).
"""
import os, shutil, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, 'tools'))
from kit_output import kit_output  # noqa: E402
from story_data import design_ref  # noqa: E402
VAN = os.path.join(ROOT, 'vanilla', 'story', 'selfie')
GEN = os.path.join(ROOT, 'portrait_kit', 'generated')
OURS = os.path.join(ROOT, 'portrait_kit', 'selfie')
PHOTOS = {'01_selfie': 'selfie', '02_selfieCampfire': 'selfieCampfire', '03_selfieGondola': 'selfieGondola'}


def blocks():
    out, cur = {}, None
    for line in open(os.path.join(ROOT, 'docs', 'selfie_kit', 'prompts.txt'), encoding='utf-8'):
        if line.startswith('#'):
            continue
        if line.startswith('=== '):
            cur = line[4:].strip(); out[cur] = ''
        elif cur:
            out[cur] += line
    common = out.pop('COMMON').strip()
    return {k: v.strip().replace('@COMMON', common) + '\n' for k, v in out.items()}


def main():
    mode = sys.argv[1] if len(sys.argv) > 1 else 'photos'
    job = sys.argv[2] if len(sys.argv) > 2 else os.path.expanduser(
        '~/Downloads/nano-banana-selfie' + ('' if mode == 'photos' else '-filter'))
    P = blocks()
    with kit_output(job) as stage:
        generate(stage, job, mode, P)


def generate(stage, job, mode, P):
    if mode == 'photos':
        for sid, name in PHOTOS.items():
            d = os.path.join(stage, sid); os.makedirs(d)
            shutil.copy(os.path.join(VAN, name + '.png'), os.path.join(d, '1_vanilla.png'))
            design_ref(ROOT, 'ds', os.path.join(d, '2_ds_turnaround.png'))
            design_ref(ROOT, 'hc', os.path.join(d, '3_hc_turnaround.png'))
            open(os.path.join(d, 'prompt.txt'), 'w', encoding='utf-8').write(P[sid])
    else:
        d = os.path.join(stage, '04_selfieFilter'); os.makedirs(d)
        shutil.copy(os.path.join(VAN, 'selfie.png'), os.path.join(d, '1_vanilla_selfie.png'))
        shutil.copy(os.path.join(VAN, 'selfieFilter.png'), os.path.join(d, '2_vanilla_filter.png'))
        shutil.copy(os.path.join(OURS, 'selfie.png'), os.path.join(d, '3_our_selfie.png'))
        open(os.path.join(d, 'prompt.txt'), 'w', encoding='utf-8').write(P['04_selfieFilter'])
    print('job ->', job)


if __name__ == '__main__':
    main()
