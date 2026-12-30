"""Expand docs/portrait-prompts.md into ready-to-paste chat messages + numbered attachments.

usage: make_chatgpt_messages.py <portrait_kit dir> <out .md>
Writes <portrait_kit>/send/NN_<id>.png (the one file to attach to message NN) and the .md.
"""
import os, shutil, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit_output import kit_output  # noqa: E402

STYLE = """STYLE LOCK — apply to every image in this conversation.
Purpose: dialogue-box portraits for a 2D platformer. Every image will be shrunk to 160×160 px, so it must read clearly when small.
Art style: match the comic panel on the LEFT of the attached board exactly — cute modern anime / chibi-leaning style, slightly large head, big glossy eyes with two white highlights and a soft gradient iris, small nose (tiny line or none), small mouth, soft pink blush ovals under the eyes. Clean, BOLD, uniform dark outline about 1.5% of the image width thick. Flat cel shading: base colour + 1 shadow tone + 1 highlight, crisp edges, no painterly texture, no grain, no glow, no lens effects. Saturated, bright colours.
Framing (very important): extreme close-up "visual novel talk sprite" crop of the head. The face fills about 70% of each panel. The top edge of the panel cuts through the top of the head accessory; the bottom edge cuts at the collar / neck bow. Head in 3/4 view turned toward the RIGHT side of the image (looking to the right) unless I say "front view". Eyes slightly above the vertical centre. Same head size and position in every image.
Background: one flat solid pure green (#00FF00) fill — no gradient, shadow, floor, pattern or scenery.
No text, letters, numbers, speech bubbles, panel borders, watermark or signature. No manga effect symbols (anger veins, sparkles, lightning) unless I ask for one."""

LOCK = {
    'ds': """CHARACTER LOCK — DeepSeek-chan, maid whale girl. Use the attached board: the comic panel on the left is the main reference, the sheets on the right show details.
- Hair: very long, thick, softly wavy. Deep royal / navy blue at the roots (#2A3C9A) shading smoothly into bright sky blue (#6BB4F0) toward the wavy tips. Full messy bangs falling between the eyes with a few strands crossing the face; long side locks framing both cheeks.
- One springy curled AHOGE loop sticking up from the top of the head.
- White frilly MAID HEADDRESS (lace-edged katyusha) on top of the head, in front of the ahoge.
- WHALE-FIN EARS: one dark navy whale flipper on each side of the head at ear height, pointing outward and slightly down, with fluffy white fur along the underside. Both always visible.
- Small light-blue ribbon bow on the side of the head near the fin, same side as on the board.
- Eyes: large, round, bright sapphire blue (#2F6BD8), lighter cyan lower half, white highlights, dark navy upper lash line. Expressive navy eyebrows.
- Skin: fair with warm pink blush. When the mouth is open a tiny cute fang may show.
- Visible clothing: navy-blue maid dress, white frilled collar / shirt front, black ribbon bow tie with a round blue gemstone in its centre, puffed navy shoulders with white frill trim.
- Personality: energetic, tsundere, cheeky genius who loves rice. Big, readable expressions.
Never change: hair colours, fins, ahoge, headdress, bow, eye colour, outfit colours.""",
    'cl': """CHARACTER LOCK — Claude-chan. Use the attached board: the comic panel on the left is the main style reference, the three-view sheet is the exact design.
- Hair: very long, straight, silky, vivid ochre-orange (#E8762C) with lighter amber highlights (#F6A25A) and darker rust shading (#B4501E). Side-swept bangs falling between the eyes with a couple of thin strands crossing the face; long locks down both sides.
- HAIR ORNAMENT (signature, always visible): a large orange layered chrysanthemum / sunburst flower with many radiating pointed petals and a round amber centre, worn high on the side of the head; under it a black satin ribbon bow with cream-white trailing ribbon tails and small cream-gold tassels. Same side as on the board.
- Earrings: small gold drop earrings with a short orange tassel.
- Eyes: warm amber-orange (#D9741E), golden lower half, white highlights; calm and gentle by default; dark brown lashes, soft orange-brown eyebrows.
- Skin: fair with light blush.
- Visible clothing: ivory high frilled collar, short ivory capelet embroidered with small orange sunburst flowers, black jabot / cravat pinned with a small orange flower brooch at the throat.
- Personality: calm, polite, elegant "ojou-sama" bookworm; reserved, kind, a little prim. Even strong expressions stay graceful.
Never change: hair colour, flower ornament, ribbon, earrings, eye colour, outfit colours.""",
}

MASTER = {
    'ds': "Make the MASTER portrait: ONE square 1024×1024 image of DeepSeek-chan following the STYLE LOCK and CHARACTER LOCK. Expression: neutral-friendly — eyes open looking right, small relaxed closed-mouth smile. This image is the identity and framing reference for every later image, so get the framing exactly right.",
    'cl': "Make the MASTER portrait: ONE square 1024×1024 image of Claude-chan following the STYLE LOCK and CHARACTER LOCK. Expression: calm, gentle closed-mouth smile, eyes half-relaxed, looking right. This image is the identity and framing reference for every later image, so get the framing exactly right.",
}

STD = """Panel 1: base expression, eyes open, mouth closed.
Panel 2: same, eyes HALF closed (blink in progress). Mouth unchanged.
Panel 3: same, eyes fully CLOSED (curved lash lines). Mouth unchanged.
Panel 4: same as panel 1 but talking — mouth open wide ("ah").
Panel 5: same as panel 1 but talking — small round mouth ("oh").
Panel 6: same as panel 1 but talking — mouth slightly open showing the top teeth ("ee")."""
PHONE = ("She holds a navy smartphone with a small white whale sticker to her ear on the LEFT side of the image; "
         "her hand and fingers are visible at the lower-left edge, partly covering her hair.")

# (id, emotion text, view, panels: None=standard 6 | str, grid 6|4, priority tier, phone)
R, F = '3/4 view, looking right', 'FRONT view, looking at the viewer'
SHEETS = [
    ('ds_normal', 'Normal — friendly and at ease, small smile', R, None, 6, 1),
    ('ds_sad', 'Sad — inner brows raised, eyes looking down-right, slight frown', R, None, 6, 1),
    ('ds_surprised', 'Surprised — eyes very wide with small pupils, brows high, small "o" mouth when idle', R, None, 6, 1),
    ('ds_angry', "Angry — sharp V brows, glaring eyes, frown (like the comic's angry face, but no pointing hand and no anger symbol)", R,
     STD.replace('mouth open wide ("ah").', 'shouting, mouth open wide with the small fang visible.'), 6, 1),
    ('ds_upset', 'Upset / annoyed — half-lidded glare, brows pulled down, sulky pout, one cheek slightly puffed (tsundere)', F, None, 6, 1),
    ('ds_distracted', 'Distracted — wide, slightly worried eyes glancing up and away, small uncertain mouth; talk mouths stay small and unsure', R, None, 6, 1),
    ('ds_determined', 'Determined — brows lowered and set, narrowed focused eyes, firm small frown; talk mouths firm', R, None, 6, 2),
    ('ds_deadpan', 'Deadpan — flat unimpressed stare, heavy lids, tiny flat mouth (also used when dozing off)', F,
     STD.replace('mouth slightly open showing the top teeth ("ee").', 'mouth slightly open, flat and bored (no teeth).'), 6, 2),
    ('ds_sadder', 'Sadder — head tilted down, bangs shading the eyes, eyes downcast and glossy, trembling frown; subdued mood but the same palette', R + ', head lowered', None, 6, 2),
    ('ds_panic', 'Panic attack — eyes squeezed shut (tight curved lines), wobbly zig-zag mouth, one sweat drop allowed, fins drooping', R,
     """Panel 1: base — eyes squeezed shut, wobbly closed mouth.
Panel 2: same, wobbly mouth open.
Panel 3: same, small "oh" mouth.
Panel 4: same, teeth clenched.
Panel 5: same as panel 1 but the whole head shaken a few pixels to the left and the eyes squeezed even tighter.
Panel 6: leave EMPTY — plain green only.""", 6, 2),
    ('ds_peaceful', 'Peaceful — eyes gently closed, soft content smile, relaxed brows (calm breathing)', R,
     """All four panels: eyes gently CLOSED.
Panel 1: soft closed-mouth smile.
Panel 2: talking, mouth open "ah".
Panel 3: talking, small "oh".
Panel 4: talking, soft "ee" showing the top teeth.""", 4, 2),
    ('ds_determinedclosed', 'Determined with eyes closed — calm focus, breathing in before a hard climb', R,
     """All four panels: eyes CLOSED, brows set.
Panel 1: mouth closed, firm.
Panel 2: talking, mouth open "ah".
Panel 3: talking, small "oh".
Panel 4: talking, "ee" showing the top teeth.""", 4, 2),
    ('ds_together', 'Together / reconciled — warm, confident, slightly teary-proud smile, a little blush; talk mouths happy', R, None, 6, 2),
    ('cl_normal', 'Normal — relaxed, gentle closed smile, eyes half-relaxed looking right', R, None, 6, 1),
    ('cl_excited', 'Excited — bright sparkling eyes, big open smile, slight blush, leaning in; talk mouths big and happy', R, None, 6, 1),
    ('cl_thinking', 'Thinking — one eyebrow raised, eyes rolled up and to the side, lips pursed; a fingertip touching the chin is allowed', R, None, 6, 1),
    ('cl_worried', 'Worried — brows tilted up, eyes wide and darting aside, small uneasy frown', R, None, 6, 1),
    ('cl_wtf', 'Confused, "what?!" — one brow shot up, the other down, eyes squinting in disbelief, mouth skewed; prim but baffled', R, None, 6, 1),
    ('cl_serious', 'Serious — level eyes, straight brows, neutral closed mouth, composed; talk mouths small and controlled', R, None, 6, 2),
    ('cl_nailedit', 'Nailed it — eyes closed, smug satisfied smile, chin slightly up; may hold a closed book against the cheek', R,
     """All four panels: eyes CLOSED.
Panel 1: smug closed-mouth smile.
Panel 2: smile with mouth open "ah".
Panel 3: small "oh".
Panel 4: wide smile showing teeth.""", 4, 2),
    ('cl_yolo', 'YOLO, selfie bravado — eyes closed, huge confident grin, peace sign beside the face', R,
     """All four panels: eyes CLOSED, peace sign beside the face.
Panel 1: closed-mouth grin.
Panel 2: grin slightly open.
Panel 3: grin a bit wider.
Panel 4: the WIDEST toothy grin.""", 4, 2),
    ('cl_normal_glance', 'Normal, side-glance blink (same face as cl_normal)', R,
     """Panel 1: eyes half-closed.
Panel 2: eyes open but glancing sideways toward the LEFT edge.
Panel 3: eyes half-closed.
Panel 4: identical to the MASTER: eyes open looking right.""", 4, 3),
]
PHONES = [('dsph_' + e, 'ds_' + e) for e in ('normal', 'sad', 'surprised', 'angry', 'upset', 'distracted')]


def sheet_msg(char, emo, view, panels, grid, phone=False):
    size, g = ('1536×1024 (landscape 3:2)', '3 columns × 2 rows') if grid == 6 else ('1024×1024 (square)', '2 columns × 2 rows')
    name = 'DeepSeek-chan' if char == 'ds' else 'Claude-chan'
    return f"""Next image. Same {name}, same STYLE LOCK and CHARACTER LOCK as above, and the same face, framing, head size, angle, hair and lighting as the MASTER image you made earlier in this chat.

Make ONE {size} image: a grid of {g} equal square panels touching each other — no gaps, borders or numbers. The attached numbered guide only shows the layout and which expression goes in which panel — do NOT copy its art style, character or colours.

Emotion: {emo}.
View: {view}.{(chr(10) + PHONE) if phone else ''}
{panels or STD}

Every panel is the identical drawing: same head pose, hair strands, accessories and position. Only the parts named for each panel change. Pure green #00FF00 background in every panel."""


def main():
    kit, out = sys.argv[1:]
    send = os.path.join(kit, 'send')
    with kit_output(send) as stage:
        write_messages(stage, kit, out)


def write_messages(send, kit, out):
    by_id = {s[0]: s for s in SHEETS}
    order = []
    for char in ('ds', 'cl'):
        order.append(('master', char))
        for tier in (1, 2, 3):
            order += [('sheet', s) for s in SHEETS if s[0].startswith(char + '_') and s[5] == tier]
        if char == 'ds':
            order += [('phone', p) for p in PHONES]
    md = ["# Messages to paste into ChatGPT (or Gemini)", "",
          "Each message: attach the ONE file named under it (from `portrait_kit/send/`), paste the text block, send.",
          "Save the image you get as `portrait_kit/generated/<save as>.png`.",
          "**Tier 1** = enough for a playable set (I fill missing emotions with the nearest one). Tier 2/3 = full set.", ""]
    n = 0
    for kind, x in order:
        n += 1
        if kind == 'master':
            char = x
            title = 'DeepSeek-chan' if char == 'ds' else 'Claude-chan'
            att = f'{n:02d}_{char}_board.png'
            shutil.copy(os.path.join(kit, 'refs', ('deepseek' if char == 'ds' else 'claude') + '_board.png'), os.path.join(send, att))
            md += [f"---", f"## {title} — start a NEW chat", "",
                   f"### {n:02d}. Master  ·  attach `{att}`  ·  save as `{char}_master.png`", "",
                   "```", STYLE, "", LOCK[char], "", MASTER[char], "```", "",
                   "If the result is off, reply: *\"Try again: keep the style lock — tighter close-up, face fills 70% of the image, looking right, flat #00FF00 background.\"* Keep regenerating until you like it; everything after copies it.", ""]
            continue
        if kind == 'sheet':
            sid, emo, view, panels, grid, tier = x
            msg = sheet_msg(sid[:2], emo, view, panels, grid)
        else:
            sid, base = x
            _, emo, view, panels, grid, _ = by_id[base]
            tier = 3
            msg = sheet_msg('ds', emo, view, panels, grid, phone=True)
        att = f'{n:02d}_{sid}_guide.png'
        shutil.copy(os.path.join(kit, 'guides', sid + '.png'), os.path.join(send, att))
        md += [f"### {n:02d}. `{sid}` (tier {tier})  ·  attach `{att}`  ·  save as `{sid}.png`", "", "```", msg, "```", ""]
    md += ["---", "## If a result drifts", "",
           "Don't edit it — regenerate with this line added in front:", "",
           "```", "Compare with the MASTER image: same face shape, same eye size, same crop, same colours. Only the expression changes.", "```", ""]
    open(out, 'w', encoding='utf-8').write('\n'.join(md))
    print(n, 'messages')


if __name__ == '__main__' and not os.environ.get('GEMINI'):
    main()


# ---------------------------------------------------------------- Gemini variant
# Gemini can't see the ChatGPT chat, so every message is self-contained and re-attaches the
# approved master + one approved example sheet next to the layout guide.
G_STYLE = STYLE.replace('match the comic panel on the LEFT of the attached board exactly',
                        'match the attached MASTER image and EXAMPLE SHEET exactly')
G_LOCK = {k: v.replace('Use the attached board: the comic panel on the left is the main reference, the sheets on the right show details.',
                       'The attached MASTER image shows the exact design.')
              .replace('Use the attached board: the comic panel on the left is the main style reference, the three-view sheet is the exact design.',
                       'The attached MASTER image shows the exact design.') for k, v in LOCK.items()}


def gemini_sheet(char, sid, emo, view, panels, grid, phone, with_example):
    size, g = ('landscape 3:2 (1536×1024)', '3 columns × 2 rows') if grid == 6 else ('square 1:1 (1024×1024)', '2 columns × 2 rows')
    if with_example:
        att = ("Attached image 1 = the approved MASTER portrait (identity, face, framing, colours).\n"
               "Attached image 2 = an approved EXAMPLE SHEET: copy its art style, line weight, head size, crop and panel layout exactly.\n"
               "Attached image 3 = a numbered layout / expression guide ONLY — do NOT copy its art style, character or colours.")
    else:
        att = ("Attached image 1 = the approved MASTER portrait (identity, face, framing, colours, art style).\n"
               "Attached image 2 = a numbered layout / expression guide ONLY — do NOT copy its art style, character or colours.")
    return f"""{G_STYLE}

{G_LOCK[char]}

{att}

Make ONE image, {size}: a grid of {g} equal square panels touching each other — no gaps, borders or numbers. Each panel is a close-up portrait of the same character, with the same face, framing, head size, angle, hair and lighting as the MASTER.

Emotion: {emo}.
View: {view}.{(chr(10) + PHONE) if phone else ''}
{panels or STD}

Every panel is the identical drawing: same head pose, hair strands, accessories and position. Only the parts named for each panel change. Pure green #00FF00 background in every panel."""


def gemini(kit, out, done=('ds_master', 'ds_normal')):
    send = os.path.join(kit, 'send_gemini')
    with kit_output(send) as stage:
        write_gemini(stage, kit, out, done)


def write_gemini(send, kit, out, done):
    gen = os.path.join(kit, 'generated')
    for f in ('ds_master', 'ds_normal'):
        if os.path.exists(os.path.join(gen, f + '.png')):
            shutil.copy(os.path.join(gen, f + '.png'), os.path.join(send, f'00_{f}{"_example_sheet" if f.endswith("normal") else ""}.png'))
    by_id = {s[0]: s for s in SHEETS}
    items = []
    for tier in (1, 2, 3):
        items += [s for s in SHEETS if s[0].startswith('ds_') and s[5] == tier]
    items += [(p, *by_id[b][1:5], 3, True) for p, b in PHONES]
    items = [i for i in items if i[0] not in done]
    cl = []
    for tier in (1, 2, 3):
        cl += [s for s in SHEETS if s[0].startswith('cl_') and s[5] == tier]
    md = ["# Messages for Gemini (self-contained)", "",
          "Use **gemini.google.com**, a NEW chat per character, with the image model **Nano Banana Pro** (in the tools / model picker, choose image creation, or the \"Thinking\"/Pro model, which uses Nano Banana Pro for images).",
          "Every message: attach ALL the files listed (from `portrait_kit/send_gemini/`; the `00_…` files are your approved images), paste the text block, send.",
          "Download the result at full size (the download button, not a screenshot) and save it as `portrait_kit/generated/<save as>.png`.", ""]
    n = 0
    md += ["---", "## DeepSeek-chan (master and `ds_normal` already done in ChatGPT)", ""]
    for s in items:
        sid, emo, view, panels, grid, tier = s[:6]
        phone = len(s) > 6
        n += 1
        g = f'{n:02d}_{sid}_guide.png'
        shutil.copy(os.path.join(kit, 'guides', sid + '.png'), os.path.join(send, g))
        md += [f"### G{n:02d}. `{sid}` (tier {tier})", "",
               f"Attach: `00_ds_master.png`, `00_ds_normal_example_sheet.png`, `{g}` · save as `{sid}.png`", "",
               "```", gemini_sheet('ds', sid, emo, view, panels, grid, phone, True), "```", ""]
    n += 1
    b = f'{n:02d}_cl_board.png'
    shutil.copy(os.path.join(kit, 'refs', 'claude_board.png'), os.path.join(send, b))
    md += ["---", "## Claude-chan — NEW chat", "", f"### G{n:02d}. Master", "",
           f"Attach: `{b}` · save as `cl_master.png` (regenerate until you like it)", "",
           "```", STYLE, "", LOCK['cl'], "", MASTER['cl'], "```", ""]
    for k, s in enumerate(cl):
        sid, emo, view, panels, grid, tier = s
        n += 1
        g = f'{n:02d}_{sid}_guide.png'
        shutil.copy(os.path.join(kit, 'guides', sid + '.png'), os.path.join(send, g))
        att = '`cl_master.png`, ' + ('' if k == 0 else '`cl_normal.png` (your first Claude sheet), ') + f'`{g}`'
        md += [f"### G{n:02d}. `{sid}` (tier {tier})", "", f"Attach: {att} · save as `{sid}.png`", "",
               "```", gemini_sheet('cl', sid, emo, view, panels, grid, False, k > 0), "```", ""]
    md += ["---", "## If a result drifts", "", "Regenerate with this line added at the top:", "",
           "```", "Compare with the MASTER image: same face shape, same eye size, same crop, same colours. Only the expression changes.", "```"]
    open(out, 'w', encoding='utf-8').write('\n'.join(md))
    print(n, 'gemini messages')


if __name__ == '__main__' and os.environ.get('GEMINI'):
    gemini(sys.argv[1], sys.argv[2])
