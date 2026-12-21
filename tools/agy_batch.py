"""Generate portrait sheets with Antigravity's image tool (agy CLI), no browser.

usage: agy_batch.py <id> [<id> ...]   [-j N]
  ids are sheet names from portrait_kit/gemini_blocks.json "save as" (e.g. ds_upset, cl_master).
Run from the repo root. Works in portrait_kit/agy/: reference images are copied there,
each prompt is written to prompt_<id>.txt, the result lands in agy/<id>.png and is copied
to portrait_kit/generated/. Logs go to agy/log_<id>.txt. Existing results are skipped.
"""
import json, os, re, shutil, subprocess, sys
from concurrent.futures import ThreadPoolExecutor

KIT = 'portrait_kit'
AGY = os.path.join(KIT, 'agy')
GEN = os.path.join(KIT, 'generated')

# File-based reference wording (agy attaches local files by name, not by position).
REFS = {
    'ds': [('ds_master.png', 'the approved MASTER portrait (identity, face, framing, colours).'),
           ('ds_example_sheet.png', 'an approved EXAMPLE SHEET: copy its art style, line weight, '
                                    'head size, crop and panel layout exactly.')],
    'cl_master': [('cl_board.png', 'the Claude-chan design board (comic panel on the left = main style '
                                   'reference, three-view sheet = exact design).'),
                  ('ds_master.png', 'a finished portrait of a DIFFERENT character from the same set: copy '
                                    'only its art style, line weight, crop, head size and framing.')],
    'cl': [('cl_master.png', 'the approved MASTER portrait (identity, face, framing, colours).'),
           ('cl_example_sheet.png', 'an approved EXAMPLE SHEET: copy its art style, line weight, '
                                    'head size, crop and panel layout exactly.')],
}
# Wording Gemini refused or that reads as hostile; same expression, softer words.
SOFTEN = [
    (r'Angry — sharp V brows, glaring eyes, frown \(like the comic\'s angry face, but no pointing hand '
     r'and no anger symbol\)\.',
     'cross and huffy (cute tsundere pout) — eyebrows pulled down into a V, narrowed eyes, small '
     'frown, cheeks slightly puffed.'),
]


def blocks():
    out = {}
    for b in json.load(open(os.path.join(KIT, 'gemini_blocks.json'))).values():
        m = re.search(r'save as `(\w+)\.png`', b['attach'])
        if m:
            out[m.group(1)] = b['text']
    return out


def prompt(sid, text):
    kind = 'cl_master' if sid == 'cl_master' else sid.split('_')[0].replace('dsph', 'ds')
    refs = REFS[kind]
    lines = [l for l in text.split('\n') if not l.startswith('Attached image')]
    text = '\n'.join(lines)
    refdesc = '\n'.join(f'File {f} = {d}' for f, d in refs)
    # put the file descriptions where the "Attached image" lines were (before "Make ONE image"/"Make the MASTER")
    i = text.find('\nMake ')
    text = text[:i] + '\n' + refdesc + '\n' + text[i:]
    if kind == 'cl_master':
        text = text.replace('Use the attached board', 'Use cl_board.png')
    for a, b in SOFTEN:
        text = re.sub(a, b, text)
    names = ' and '.join(f for f, _ in refs)
    head = (f'Use your image generation tool with {names} in this folder as reference images, and save '
            f'the result as {sid}.png in this folder (convert to PNG if the tool gives another format). '
            f'Do not write code; generate the image directly. Generate it once, check it against the '
            f'instructions, and regenerate only if a panel is clearly wrong.\n\n')
    return head + text


QUOTA = []   # set once a run reports the image quota is used up; later jobs are skipped


def run(sid, text):
    out = os.path.join(AGY, sid + '.png')
    if os.path.exists(out):
        return sid, 'skip (exists)'
    if QUOTA:
        return sid, 'skipped (quota exhausted)'
    p = os.path.join(AGY, f'prompt_{sid}.txt')
    open(p, 'w').write(prompt(sid, text))
    with open(os.path.join(AGY, f'log_{sid}.txt'), 'w') as log:
        r = subprocess.run(['agy', '-p', open(p).read(), '--mode', 'accept-edits', '--print-timeout', '900s'],
                           cwd=AGY, stdout=log, stderr=subprocess.STDOUT)
    if os.path.exists(out):
        shutil.copy(out, os.path.join(GEN, sid + '.png'))
        return sid, 'ok'
    if re.search(r'RESOURCE_EXHAUSTED|quota', open(os.path.join(AGY, f'log_{sid}.txt')).read(), re.I):
        QUOTA.append(sid)
        return sid, 'FAILED (image quota exhausted)'
    return sid, f'FAILED (exit {r.returncode}, see log_{sid}.txt)'


def main():
    args = sys.argv[1:]
    jobs = 3
    if '-j' in args:
        k = args.index('-j'); jobs = int(args[k + 1]); del args[k:k + 2]
    os.makedirs(AGY, exist_ok=True); os.makedirs(GEN, exist_ok=True)
    for src, dst in [('send_gemini/00_ds_master.png', 'ds_master.png'),
                     ('send_gemini/00_ds_normal_example_sheet.png', 'ds_example_sheet.png'),
                     ('send_gemini/19_cl_board.png', 'cl_board.png')]:
        if not os.path.exists(os.path.join(AGY, dst)):
            shutil.copy(os.path.join(KIT, src), os.path.join(AGY, dst))
    b = blocks()
    with ThreadPoolExecutor(jobs) as ex:
        for sid, status in ex.map(lambda s: run(s, b[s]), args):
            print(f'{sid}: {status}', flush=True)


if __name__ == '__main__':
    main()
