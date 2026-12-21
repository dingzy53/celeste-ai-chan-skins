"""Composite the chapter-end screens from Content/Graphics/CompleteScreens.xml, the way the game lays them out.

usage: complete_screens.py [--story DIR] [--xml FILE] [--out DIR] [--frame N] [Screen ...]
  --story  unpacked story atlases, one folder per atlas, padded (tools/unpack_atlas.py --pad);
           default vanilla/story. Point it at a folder with replacement layers to preview new art.
  --out    where the 1920x1080 PNGs go (default build/complete)
  --frame  which frame of animated layers to draw (default 0)

Layout, per layer (CompleteRenderer.ImageLayer):
  position = (x, y) + the screen's <offset>, then parallax: lerp(position, position + scroll, factor)
  with scroll = -<center> (where the camera rests); `scroll` sets both factors, `scrollX`/`scrollY` one.
  The padded frame is drawn with its top-left there, scaled by the layer's `scale` (default 1).
  `img` is a comma list of animation frames; `---` is a blank frame. <ui> marks where the text goes.
"""
import os, sys, argparse
import xml.etree.ElementTree as ET
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
W, H = 1920, 1080


def pos(el, default=(0.0, 0.0)):
    if el is None:
        return default
    return float(el.get('x', 0)), float(el.get('y', 0))


def screens(xml_path):
    """[(screen name, atlas, [layer dict])] in file order."""
    out = []
    for scr in ET.parse(xml_path).getroot():
        offset = pos(scr.find('offset'))
        center = pos(scr.find('center'))
        layers = []
        for el in scr.find('layers'):
            if el.tag != 'layer':
                continue
            if el.get('scroll') is not None:
                fx = fy = float(el.get('scroll'))
            else:
                fx, fy = float(el.get('scrollX', 0)), float(el.get('scrollY', 0))
            x, y = pos(el)
            layers.append(dict(
                imgs=[None if i.strip() == '---' else i.strip() for i in el.get('img').split(',')],
                x=x + offset[0], y=y + offset[1], fx=fx, fy=fy,
                scale=float(el.get('scale', 1)), alpha=float(el.get('alpha', 1))))
        out.append((scr.tag, scr.get('atlas'), center, layers))
    return out


def image_names(layers):
    return sorted({i for l in layers for i in l['imgs'] if i})


def composite(story_dir, atlas, center, layers, frame=0):
    canvas = Image.new('RGBA', (W, H), (0, 0, 0, 255))
    scroll = (-center[0], -center[1])
    for l in layers:
        name = l['imgs'][frame % len(l['imgs'])]
        if name is None:
            continue
        img = Image.open(os.path.join(story_dir, atlas, name + '.png')).convert('RGBA')
        if l['scale'] != 1:
            img = img.resize((round(img.width * l['scale']), round(img.height * l['scale'])), Image.NEAREST)
        if l['alpha'] != 1:
            a = img.getchannel('A').point(lambda v: round(v * l['alpha']))
            img.putalpha(a)
        px = l['x'] + (scroll[0]) * l['fx']
        py = l['y'] + (scroll[1]) * l['fy']
        layer = Image.new('RGBA', (W, H))
        layer.paste(img, (round(px), round(py)))
        canvas = Image.alpha_composite(canvas, layer)
    return canvas


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--story', default=os.path.join(ROOT, 'vanilla', 'story'))
    ap.add_argument('--xml', default=os.path.join(ROOT, 'vanilla', 'CompleteScreens.xml'))
    ap.add_argument('--out', default=os.path.join(ROOT, 'build', 'complete'))
    ap.add_argument('--frame', type=int, default=0)
    ap.add_argument('only', nargs='*')
    a = ap.parse_args(argv)
    os.makedirs(a.out, exist_ok=True)
    for name, atlas, center, layers in screens(a.xml):
        if a.only and name not in a.only:
            continue
        composite(a.story, atlas, center, layers, a.frame).convert('RGB').save(os.path.join(a.out, name + '.png'))
        print('wrote', name)


if __name__ == '__main__':
    main()
