"""Build the Nano Banana job for the chapter-end screen character layers (tools/story_data.py).

usage: make_story_kit.py [<job dir>]           default ~/Downloads/nano-banana-story
       make_story_kit.py rim [<job dir>]       default ~/Downloads/nano-banana-story-rim
           TheFall 05b5 (the rim-lit 06): needs our 06 in mod_story (build_story_art.py)

Per sheet: 1_layer.png (the vanilla layer cropped to its content + a margin, on the key colour),
2_screen.png (the composited screen, build/complete/<screen>.png from tools/complete_screens.py),
3_.. the masters of the characters drawn in it, prompt.txt. The crop boxes go to
docs/story_kit/plan.json for tools/build_story_art.py.
"""
import json, os, sys
from PIL import Image

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit_output import kit_output  # noqa: E402
from story_data import LAYERS, KEYS, OUT_KEY, RIM, design_ref  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SCREEN = {'TheFall': 'Fall', 'SummitEnd': 'Summit'}
CAST = {
    'ds': 'DeepSeek-chan (maid whale girl): very long wavy hair, deep navy roots fading to sky-blue '
          'tips, a curled ahoge, a white frilly maid headdress, dark navy whale-fin ears with white fur '
          'underneath, sapphire-blue eyes; outdoors she wears a navy winter coat',
    'hc': 'Claude-chan: very long straight ochre-orange hair, a big orange sunburst flower ornament with a black ribbon bow and cream tails, amber eyes; her OWN outfit from the turnaround: a long ankle-length white dress with orange and black layered panels and orange embroidery, a frilled ruffle hem, a black corset waist with gold chain and orange tassel, a white capelet with orange flower embroidery, puffed sleeves with frilled cuffs, a black cravat with an orange flower brooch, white lace-up boots. NO scarf, NO trousers, NO jacket or plaid shirt (those were the original man\'s)',
    'gpt': 'GPT-chan (white dragon girl): long wavy white hair, two curved white dragon horns, pointed '
           'ears, violet-grey eyes, a white dress, small white dragon wings and tail',
    'gm': 'Gemini-chan (cat girl): curly hair fading from blue to violet-pink, blue cat ears, red and '
          'amber eyes, four-point star hair ornaments, a navy-purple top',
    'px': 'Proxy-chan (DeepSeek-chan\'s dark double): long dark-purple tentacle-like hair, pink eyes, '
          'a dark purple dress',
}


def on(im, box, colour):
    bg = Image.new('RGBA', (box[2] - box[0], box[3] - box[1]), KEYS[colour] + (255,))
    bg.alpha_composite(im.crop(box))
    return bg.convert('RGB')


def rim(job):
    atlas, src, out = RIM
    spec = json.load(open(os.path.join(ROOT, 'docs', 'story_kit', 'plan.json')))['tf_06']
    box = tuple(spec['box'])
    with kit_output(job) as stage:
        write_rim(stage, atlas, src, out, box)
    print('rim job ->', job)


def write_rim(job, atlas, src, out, box):
    d = os.path.join(job, 'tf_05b5')
    os.makedirs(d)
    v = lambda n: Image.open(os.path.join(ROOT, 'vanilla', 'story', atlas, n + '.png')).convert('RGBA')
    on(v(src), box, 'green').save(os.path.join(d, '1_vanilla_06.png'))
    on(v(out), box, 'green').save(os.path.join(d, '2_vanilla_05b5.png'))
    ours = Image.open(os.path.join(ROOT, 'mod_story', 'Graphics', 'Atlases', atlas, src + '.png')).convert('RGBA')
    on(ours, box, 'green').save(os.path.join(d, '3_our_06.png'))
    text = open(os.path.join(ROOT, 'docs', 'story_kit', 'prompt.txt'), encoding='utf-8').read()
    open(os.path.join(d, 'prompt.txt'), 'w', encoding='utf-8').write(text.split('=== RIM\n', 1)[1])


def main():
    if sys.argv[1:2] == ['rim']:
        return rim(sys.argv[2] if len(sys.argv) > 2 else os.path.expanduser('~/Downloads/nano-banana-story-rim'))
    job = sys.argv[1] if len(sys.argv) > 1 else os.path.expanduser('~/Downloads/nano-banana-story')
    tmpl = open(os.path.join(ROOT, 'docs', 'story_kit', 'prompt.txt'), encoding='utf-8').read().split('\n=== RIM')[0]
    with kit_output(job) as stage:
        generate(stage, job, tmpl)


def generate(stage, job, tmpl):
    plan = {}
    for n, (sid, (atlas, layer, key, who, what)) in enumerate(LAYERS.items(), 1):
        d = os.path.join(stage, f'{n:02d}_{sid}')
        os.makedirs(d)
        im = Image.open(os.path.join(ROOT, 'vanilla', 'story', atlas, layer + '.png')).convert('RGBA')
        x0, y0, x1, y1 = im.getbbox()
        m = 12
        box = (max(x0 - m, 0), max(y0 - m, 0), min(x1 + m, im.width), min(y1 + m, im.height))
        crop = im.crop(box)
        bg = Image.new('RGBA', crop.size, KEYS[key] + (255,))
        bg.alpha_composite(crop)
        bg.convert('RGB').save(os.path.join(d, '1_layer.png'))
        scr = Image.open(os.path.join(ROOT, 'build', 'complete', SCREEN.get(atlas, atlas) + '.png')).convert('RGB')
        scr.thumbnail((1280, 1280))
        scr.save(os.path.join(d, '2_screen.png'))
        cast = []
        for k, c in enumerate(who, 3):
            kind = design_ref(ROOT, c, os.path.join(d, f'{k}_{c}_design.png'))
            what_is = 'her character turnaround (front, side, back)' if kind == 'turnaround' else 'her design'
            cast.append(f'- image {k}, {what_is}: {CAST[c]}.')
        out = OUT_KEY.get(sid, 'green')
        text = (tmpl.replace('{KEYNAME}', key).replace('{OUTNAME}', out)
                .replace('{OUTHEX}', '#%02X%02X%02X' % KEYS[out])
                .replace('{WHAT}', what[0].upper() + what[1:]).replace('{CAST}', '\n'.join(cast)))
        open(os.path.join(d, 'prompt.txt'), 'w', encoding='utf-8').write(text)
        plan[sid] = {'sheet': os.path.basename(d), 'atlas': atlas, 'layer': layer, 'key': out,
                     'box': box, 'size': im.size}
    json.dump(plan, open(os.path.join(ROOT, 'docs', 'story_kit', 'plan.json'), 'w'), indent=1)
    print(len(plan), 'sheets ->', job)


if __name__ == '__main__':
    main()
