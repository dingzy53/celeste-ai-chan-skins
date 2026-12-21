"""Which chapter-end screen layers get redrawn, by whom, and which are derived mechanically.

Shared by tools/make_story_kit.py (Nano Banana job) and tools/build_story_art.py (into mod_story/).
Layers are the padded full-frame images in vanilla/story/<Atlas>/ (tools/fetch_vanilla.sh).
"""
# sheet id: (atlas, layer, key colour, masters, what to draw)
# key: the flat colour the VANILLA layer is shown on (magenta where it holds greens). The result is
# always asked for on green (OUT_KEY overrides), which is keyed out.
LAYERS = {
    'fc_10': ('ForsakenCity', '10', 'green', ['ds'],
              'DeepSeek-chan asleep, leaning back on a sled in her navy winter coat and a scarf, '
              'hands tucked in, the purple bird perched on her head as in image 1, her long navy-to-'
              'sky-blue hair spilling over the sled'),
    'os_08': ('OldSite', '08', 'green', ['ds'],
              'small DeepSeek-chan in a navy winter coat standing at the old payphone, holding the '
              'receiver to her ear; the payphone and lamp stay exactly as in image 1'),
    'cr_01': ('CelestialResort', '01', 'green', ['ds'],
              'DeepSeek-chan as a dark backlit silhouette running to the right, her very long hair '
              'streaming behind her, deep navy with a faint blue rim light (instead of the red)'),
    'cr_05a': ('CelestialResort', '05a', 'magenta', ['gm'],
               'Gemini-chan seen from behind, the back of her head and shoulders: blue-to-violet '
               'curly hair with cat ears, her navy-purple top instead of the green jacket'),
    'cr_05b': ('CelestialResort', '05b', 'magenta', ['gm'],
               "Gemini-chan's arm reaching out with an open hand, in her navy-purple sleeve instead "
               'of the green one'),
    'cr_06': ('CelestialResort', '06', 'green', ['gm'],
              "Gemini-chan's dark boss form: a huge black shadow mass with red-glowing flame edges, "
              'now shaped like a giant shadow CAT: two pointed cat ears on top, the same two '
              'red-glowing eyes'),
    'cl_07': ('Cliffside', '07', 'magenta', ['hc', 'ds'],
              'Claude-chan (left, replaces the bearded man; in her own long white dress and capelet '
              'from her turnaround, with a big backpack on its straps) and DeepSeek-chan (right, navy winter coat, backpack) looking at a phone '
              'together and laughing'),
    'mt_09a': ('MirrorTemple', '09a', 'magenta', ['ds', 'hc'],
               'only the two small figures at the top left change: DeepSeek-chan helping '
               'Claude-chan; the mint snowy ground stays exactly the same'),
    'mt_09b': ('MirrorTemple', '09b', 'magenta', ['ds', 'hc'],
               'DeepSeek-chan (front, peeking out with a determined frown, navy hair, whale-fin '
               "ears) carrying Claude-chan on her back; Claude-chan's arm in her white puffed sleeve with "
               'a frilled cuff waves; the big backpack and bedroll stay as in image 1'),
    'tf_03a': ('TheFall', '03a', 'magenta', ['gpt'],
               'GPT-chan (replaces the old lady): sitting on the rock, white long hair, white '
               'dragon horns, a white dress, her dragon-head staff, the blue bird resting beside her'),
    'tf_03b': ('TheFall', '03b', 'magenta', ['hc'],
               'Claude-chan (replaces the bearded man) sitting relaxed and leaning back on one arm, '
               'in her own long white layered dress (the skirt spread over her legs), capelet and '
               'lace-up boots from her turnaround'),
    'tf_06': ('TheFall', '06', 'green', ['ds'],
              'DeepSeek-chan standing, eyes closed, hands crossed over her heart, in her navy winter '
              'coat, her very long hair flowing down on both sides inside the same outline as image 1'),
    'si_10': ('SummitIntro', '10', 'green', ['ds'],
              'DeepSeek-chan seen from behind, arms out, her long navy-to-sky-blue hair blown to the '
              'right by the wind; navy coat and dark trousers'),
    'se_08': ('SummitEnd', '08', 'green', ['ds'],
              'only the small figure sitting on top of the cliff changes: DeepSeek-chan hugging her '
              'knees (navy hair with the white headdress, navy coat); the purple cliff stays exactly'),
    'core_05': ('Core', '05', 'green', ['ds', 'px'],
                'DeepSeek-chan and Proxy-chan merged into one, floating and hugging a glowing heart: '
                "DeepSeek-chan's face and coat, with Proxy-chan's long dark-purple tentacle hair "
                'flowing out around her instead of the pink one'),
}
MASTERS = {'ds': 'ds_master.png', 'hc': 'hc_master.png', 'gpt': 'gpt_master.png',
           'gm': 'gm_master.png', 'px': 'px_master.png'}
# Design references for the painted art: the community turnarounds (front/side/back, local only in
# ref/community/, gitignored). The portrait masters drew faces too close to the vanilla people
# (Claude-chan came out with Theo's face), so the turnarounds are used where one exists.
TURNAROUNDS = {'ds': 'ref/community/deepseek/iphsiibl-03-long-skirt-maid.webp',
               'hc': 'ref/community/claude/zengas7-三视图.png',
               'gpt': 'ref/community/gpt/gpt_turnaround.webp',
               'gm': 'ref/community/gemini/gemini_turnaround.webp'}


def design_ref(root, c, dst):
    """Write character c's design reference to dst (png): its turnaround, else its portrait master."""
    import os
    from PIL import Image
    src = TURNAROUNDS.get(c)
    if src and os.path.exists(os.path.join(root, src)):
        Image.open(os.path.join(root, src)).convert('RGB').save(dst)
        return 'turnaround'
    Image.open(os.path.join(root, 'portrait_kit', 'generated', MASTERS[c])).save(dst)
    return 'master'


OUT_KEY = {'mt_09a': 'magenta'}   # its mint ground is green
KEYS = {'green': (0, 255, 0), 'magenta': (255, 0, 255)}

# Second pass (needs our approved TheFall 06): 05b5 is 06 with a hand-painted magenta rim light.
RIM = ('TheFall', '06', '05b5')
# mechanical layers: (atlas, out layer) <- recipe
# fade: vanilla 05b0-4 are 05b5 premultiplied-faded to 0, 20, 40, 60, 80 %.
# hair: recolour Madeline's red-maroon hair strands to DeepSeek-chan's navy.
DERIVED = {('TheFall', f'05b{i}'): ('fade', '05b5') for i in range(0, 5)}
DERIVED.update({('SummitEnd', n): ('hair', None) for n in
                ['07a', '07b', '07c', '07d', '09a', '09b', '09c', '09d', '09e', '09f', '09g', '09h']})
HAIR_RAMP = [(0x14, 0x1C, 0x4A), (0x22, 0x34, 0x8C), (0x2F, 0x58, 0xC0), (0x5A, 0x9A, 0xE6), (0x9C, 0xD0, 0xF8)]

# Farewell ending (Farewell atlas, 1920x1080 frames; every frame is an opaque rectangle at its box).
# lock: drawn first from the vanilla frame alone. rest: drawn with its lock result attached.
# Overlays (01, 15-17, 19, 20) are small patches over a base frame: the chat redraws the whole base
# with the patch's change (vanilla base + patch as image 1), and the builder crops the patch box.
FAREWELL_LOCK = {
    '07': 'a huge close-up of DeepSeek-chan\'s face filling the frame: big wide-open sapphire eyes, '
          'small open mouth, stunned; her navy bangs fall over the top, fins at the sides',
    '00': 'a framed close-up of DeepSeek-chan\'s face with eyes squeezed shut and tears, a small '
          'frown, on a warm yellow background',
    '14': 'the bedroom: DeepSeek-chan lying in bed under the yellow checked blanket, awake; the room, '
          'furniture and objects stay the same',
    '18': 'the bedroom at night: DeepSeek-chan (seen from behind, navy-to-blue hair, white headdress) '
          'sitting at the computer desk; the room and objects stay the same',
}
FAREWELL_REST = {   # frame: (lock frame, base frame the patch sits on or None)
    '02': ('07', None), '03': ('07', None), '04': ('07', None), '05': ('07', None),
    '06': ('07', None), '08': ('07', None), '12': ('07', None), '13': ('07', None),
    '09': ('00', None), '10': ('00', None), '11': ('00', None), '01': ('00', '00'),
    '15': ('14', '14'), '16': ('14', '14'), '17': ('14', '14'),
    '19': ('18', '18'), '20': ('18', '18'),
}
# 21-picture (old photo: young GPT-chan with ZipZipPipe's Microsoft Copilot-chan): its own prompt,
# docs/story_kit/picture_prompt.txt; the builder keeps vanilla's torn-edge alpha.
# 21, 21-window, 21-button, 21-cursor (computer UI) stay vanilla.
